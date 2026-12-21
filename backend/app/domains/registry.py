from typing import Dict, List, Optional
from app.domains.base import DomainAdapter
from app.domains.primary_domains import (
    build_banking_adapter,
    build_it_operations_adapter,
    build_manufacturing_adapter,
)
from app.domains.secondary_domains import build_secondary_adapters


class DomainRegistry:
    def __init__(self) -> None:
        self._adapters: Dict[str, DomainAdapter] = {}
        for adapter in [
            build_it_operations_adapter(),
            build_banking_adapter(),
            build_manufacturing_adapter(),
        ]:
            self._adapters[adapter.key] = adapter
        self._adapters.update(build_secondary_adapters())

    def get(self, domain_key: str) -> Optional[DomainAdapter]:
        return self._adapters.get(domain_key)

    def list_all(self) -> List[DomainAdapter]:
        return list(self._adapters.values())

    def keys(self) -> List[str]:
        return list(self._adapters.keys())


domain_registry = DomainRegistry()
