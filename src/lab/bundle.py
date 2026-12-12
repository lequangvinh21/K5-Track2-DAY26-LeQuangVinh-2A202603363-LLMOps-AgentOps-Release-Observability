"""Release unit = config bundle có version (slide §2).

Một bundle gom mọi thứ quyết định hành vi của trợ lý: model, tham số decoding, prompt và tool schema.
Bundle được định danh bằng content hash (digest) để rollback khôi phục đúng thứ đã chạy.
"""

import hashlib
import json
import math
from dataclasses import dataclass
from pathlib import Path

import yaml

# Các trường quyết định hành vi -> phải nằm trong digest.
PINNED_FIELDS = ("model", "params", "prompt", "tools")
# Các trường mô tả (name, description, commit_message, ...) KHÔNG được làm đổi digest.


def compute_digest(data: dict) -> str:
    """Tính content hash của bundle.

    Yêu cầu (có test công khai và test ẩn kiểm tra):
    - Chỉ dùng các trường trong PINNED_FIELDS có mặt trong `data`; bỏ qua mọi trường khác.
    - Kết quả không phụ thuộc thứ tự key, kể cả key lồng bên trong (ví dụ trong `params`).
    - Đổi bất kỳ giá trị nào trong PINNED_FIELDS (ví dụ temperature 0.2 -> 0.3) phải ra digest khác.
    - Định dạng trả về: "sha256:" + 16 ký tự hex đầu tiên của SHA-256, ví dụ "sha256:3f2a9c0d11b4e7aa".
    """
    pinned = {key: data[key] for key in PINNED_FIELDS if key in data}
    canonical = json.dumps(pinned, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    return f"sha256:{_sha(canonical)[:16]}"


@dataclass
class Bundle:
    path: Path
    data: dict
    digest: str

    @property
    def name(self) -> str:
        return self.data.get("name", self.path.stem)

    @property
    def model(self) -> str:
        return self.data["model"]

    @property
    def prompt(self) -> str:
        return self.data["prompt"]

    @property
    def params(self) -> dict:
        return self.data.get("params", {})

    @property
    def tools(self) -> list:
        return self.data.get("tools", [])


def load_bundle(path) -> Bundle:
    path = Path(path)
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        raise ValueError(f"{path}: YAML không hợp lệ") from exc
    if not isinstance(data, dict):
        raise ValueError(f"{path}: bundle phải là một mapping")
    missing = [k for k in ("model", "prompt") if k not in data]
    if missing:
        raise ValueError(f"{path}: bundle thiếu trường {missing}")
    for key in ("model", "prompt"):
        if not isinstance(data[key], str) or not data[key].strip():
            raise ValueError(f"{path}: {key} phải là chuỗi không rỗng")
    params = data.get("params", {})
    if not isinstance(params, dict):
        raise ValueError(f"{path}: params phải là một mapping")
    if "temperature" in params:
        value = params["temperature"]
        if type(value) not in (int, float) or not 0 <= value < math.inf:
            raise ValueError(f"{path}: temperature phải là số hữu hạn không âm")
    if "max_tokens" in params:
        value = params["max_tokens"]
        if type(value) is not int or value <= 0:
            raise ValueError(f"{path}: max_tokens phải là số nguyên dương")
    tools = data.get("tools", [])
    if not isinstance(tools, list):
        raise ValueError(f"{path}: tools phải là một danh sách")
    for tool in tools:
        if not isinstance(tool, dict) or not isinstance(tool.get("name"), str) or not tool["name"].strip():
            raise ValueError(f"{path}: mỗi tool phải có tên hợp lệ")
        if not isinstance(tool.get("parameters", {}), dict):
            raise ValueError(f"{path}: parameters của tool phải là một mapping")
    try:
        digest = compute_digest(data)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{path}: các trường pinned phải biểu diễn được bằng JSON") from exc
    return Bundle(path=path, data=data, digest=digest)


def save_bundle(data: dict, path) -> Bundle:
    path = Path(path)
    path.write_text(yaml.safe_dump(data, allow_unicode=True, sort_keys=False, width=1000), encoding="utf-8")
    return load_bundle(path)


def diff_bundles(a: dict, b: dict) -> list[str]:
    """Liệt kê các trường pinned khác nhau giữa hai bundle (dùng khi điều tra sự cố)."""
    out = []
    for key in PINNED_FIELDS:
        if json.dumps(a.get(key), sort_keys=True, ensure_ascii=False) != json.dumps(b.get(key), sort_keys=True, ensure_ascii=False):
            out.append(key)
    return out


def _sha(text: str) -> str:  # tiện ích dùng chung
    return hashlib.sha256(text.encode("utf-8")).hexdigest()
