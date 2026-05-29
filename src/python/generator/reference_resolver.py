"""
FHIR 资源引用一致性维护器
确保生成的多条资源之间引用关系（如 Patient→Encounter→Observation）保持正确
"""

import uuid
import hashlib
from typing import Dict, List, Optional, Any, Set
from dataclasses import dataclass, field
from enum import Enum


class ReferenceType(Enum):
    """引用类型"""
    INTERNAL = "internal"      # 内部引用（如 Bundle 内的引用）
    EXTERNAL = "external"       # 外部引用（如跨 Bundle 引用）
    RESOURCE = "resource"       # 资源引用（如 Patient/id）
    URL = "url"                 # URL 引用


@dataclass
class ResourceReference:
    """资源引用"""
    source_type: str           # 源资源类型
    source_id: str             # 源资源 ID
    target_type: str           # 目标资源类型
    target_id: str             # 目标资源 ID
    reference_type: ReferenceType = ReferenceType.INTERNAL
    path: str = ""             # 引用字段路径


@dataclass
class ReferenceGraph:
    """引用图"""
    nodes: Dict[str, Set[str]] = field(default_factory=dict)  # resource_type -> set of ids
    edges: List[ResourceReference] = field(default_factory=list)

    def add_node(self, resource_type: str, resource_id: str):
        """添加节点"""
        if resource_type not in self.nodes:
            self.nodes[resource_type] = set()
        self.nodes[resource_type].add(resource_id)

    def has_node(self, resource_type: str, resource_id: str) -> bool:
        """检查节点是否存在"""
        return resource_type in self.nodes and resource_id in self.nodes[resource_type]

    def add_edge(self, reference: ResourceReference):
        """添加边"""
        self.edges.append(reference)

    def get_references_to(self, resource_type: str, resource_id: str) -> List[ResourceReference]:
        """获取指向特定资源的所有引用"""
        return [
            ref for ref in self.edges
            if ref.target_type == resource_type and ref.target_id == resource_id
        ]


class IDGenerator:
    """ID 生成策略"""

    @staticmethod
    def generate_uuid() -> str:
        """生成 UUID v4 格式 ID"""
        return str(uuid.uuid4())

    @staticmethod
    def generate_deterministic(text: str, prefix: str = "") -> str:
        """生成确定性 ID（基于输入文本的哈希）"""
        hash_val = hashlib.md5(text.encode()).hexdigest()[:12]
        if prefix:
            return f"{prefix}-{hash_val}"
        return hash_val

    @staticmethod
    def generate_counter(resource_type: str, counter: int) -> str:
        """生成计数器格式 ID"""
        return f"{resource_type.lower()}-{counter:05d}"

    @staticmethod
    def generate_human_readable(resource_type: str, seed: Any) -> str:
        """生成人类可读的 ID"""
        hash_val = hashlib.sha256(str(seed).encode()).hexdigest()[:8]
        return f"{resource_type[:3].upper()}-{hash_val}"


class ReferenceResolver:
    """引用解析器，维护资源间引用关系"""

    def __init__(self, bundle_mode: bool = False):
        self.bundle_mode = bundle_mode
        self.reference_graph = ReferenceGraph()
        self.id_cache: Dict[str, str] = {}  # type:id -> resolved_id
        self.pending_references: Dict[str, List[ResourceReference]] = {}  # 等待解析的引用
        self.generated_resources: Dict[str, List[Dict]] = {}  # 已生成的资源
        self.counters: Dict[str, int] = {}  # 每个资源类型的计数器

    def register_resource(
        self,
        resource_type: str,
        resource: Dict[str, Any],
        resource_id: Optional[str] = None
    ) -> str:
        """
        注册生成的资源，获取一致的 ID
        """
        if resource_id is None:
            resource_id = resource.get('id')

        if resource_id is None:
            resource_id = self._generate_id(resource_type)

        # 确保 ID 一致性
        cache_key = f"{resource_type}:{resource_id}"
        if cache_key not in self.id_cache:
            self.id_cache[cache_key] = resource_id

        # 更新 resource 的 id
        resource['id'] = resource_id

        # 记录到已生成资源
        if resource_type not in self.generated_resources:
            self.generated_resources[resource_type] = []
        self.generated_resources[resource_type].append(resource)

        # 添加到引用图
        self.reference_graph.add_node(resource_type, resource_id)

        # 处理等待中的引用
        self._resolve_pending_references(resource_type, resource_id)

        return resource_id

    def add_reference(
        self,
        source_type: str,
        source_id: str,
        target_type: str,
        target_id: str,
        reference_path: str = ""
    ) -> ResourceReference:
        """
        添加引用关系
        """
        reference = ResourceReference(
            source_type=source_type,
            source_id=source_id,
            target_type=target_type,
            target_id=target_id,
            path=reference_path
        )

        # 检查目标是否已知
        if self.reference_graph.has_node(target_type, target_id):
            reference.reference_type = ReferenceType.INTERNAL
            self.reference_graph.add_edge(reference)
        else:
            # 记录为等待解析的引用
            if target_type not in self.pending_references:
                self.pending_references[target_type] = []
            self.pending_references[target_type].append(reference)

        return reference

    def resolve_reference(
        self,
        target_type: str,
        target_id: Optional[str] = None,
        resource: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        解析引用，返回引用字符串
        """
        if resource and not target_id:
            target_id = resource.get('id')

        if not target_id:
            target_id = self._generate_id(target_type)

        # 检查是否已知
        cache_key = f"{target_type}:{target_id}"
        if cache_key not in self.id_cache:
            # 注册新资源
            self.register_resource(target_type, {'id': target_id})
        else:
            target_id = self.id_cache[cache_key]

        return f"{target_type}/{target_id}"

    def get_reference_string(self, target_type: str, target_id: str) -> str:
        """获取标准的 FHIR 引用字符串"""
        return f"{target_type}/{target_id}"

    def _generate_id(self, resource_type: str) -> str:
        """生成 ID"""
        if resource_type not in self.counters:
            self.counters[resource_type] = 0

        self.counters[resource_type] += 1
        return IDGenerator.generate_counter(resource_type, self.counters[resource_type])

    def _resolve_pending_references(self, resource_type: str, resource_id: str):
        """解析等待中的引用"""
        if resource_type in self.pending_references:
            for ref in self.pending_references[resource_type]:
                ref.target_id = resource_id
                self.reference_graph.add_edge(ref)
            del self.pending_references[resource_type]

    def generate_reference_map(self) -> Dict[str, Dict[str, str]]:
        """生成引用映射（用于调试）"""
        return {
            f"{res_type}": {rid: rid for rid in ids}
            for res_type, ids in self.reference_graph.nodes.items()
        }

    def export_dot_graph(self) -> str:
        """导出 DOT 格式的引用图（用于调试/可视化）"""
        lines = ["digraph references {", "  rankdir=LR;"]

        # 添加节点
        for res_type, ids in self.reference_graph.nodes.items():
            for rid in ids:
                lines.append(f'  "{res_type}/{rid}" [label="{res_type}"];')

        # 添加边
        for ref in self.reference_graph.edges:
            lines.append(
                f'  "{ref.source_type}/{ref.source_id}" -> "{ref.target_type}/{ref.target_id}";'
            )

        lines.append("}")
        return "\n".join(lines)

    def validate_references(self) -> List[Dict[str, Any]]:
        """验证所有引用的有效性"""
        errors = []

        for ref in self.reference_graph.edges:
            if not self.reference_graph.has_node(ref.target_type, ref.target_id):
                errors.append({
                    'source': f"{ref.source_type}/{ref.source_id}",
                    'target': f"{ref.target_type}/{ref.target_id}",
                    'path': ref.path,
                    'error': 'Referenced resource not found'
                })

        return errors

    def reset(self):
        """重置解析器状态"""
        self.reference_graph = ReferenceGraph()
        self.id_cache.clear()
        self.pending_references.clear()
        self.generated_resources.clear()
        self.counters.clear()


class BundleReferenceResolver(ReferenceResolver):
    """Bundle 级别的引用解析器"""

    def __init__(self):
        super().__init__(bundle_mode=True)
        self.bundle_entries: List[Dict] = []

    def create_bundle_entry(
        self,
        resource_type: str,
        resource: Dict[str, Any],
        full_url: Optional[str] = None
    ) -> Dict[str, Any]:
        """创建 Bundle 条目"""
        if full_url is None:
            full_url = f"{resource_type}/{resource['id']}"

        entry = {
            'fullUrl': full_url,
            'resource': resource
        }

        self.bundle_entries.append(entry)
        return entry

    def generate_bundle(
        self,
        bundle_type: str = "collection",
        resource_type: Optional[str] = None
    ) -> Dict[str, Any]:
        """生成 FHIR Bundle"""
        bundle = {
            'resourceType': 'Bundle',
            'type': bundle_type,
            'entry': self.bundle_entries
        }

        if resource_type:
            bundle['type'] = 'searchset'

        return bundle


def create_reference_resolver(bundle_mode: bool = False) -> ReferenceResolver:
    """创建引用解析器"""
    if bundle_mode:
        return BundleReferenceResolver()
    return ReferenceResolver()