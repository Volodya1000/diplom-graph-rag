from typing import Dict, List, Optional
from pydantic import BaseModel, Field


class CommunityNode(BaseModel):
    name: str
    type: str


class CommunityEdge(BaseModel):
    source: str
    type: str
    target: str


class CommunityHub(BaseModel):
    name: str
    degree: int


class CommunityBoundaryNode(BaseModel):
    name: str
    degree: int


class GraphCommunity(BaseModel):
    community_id: int
    level: int = 0
    name: Optional[str] = None
    summary: Optional[str] = None
    member_ids: List[str] = Field(default_factory=list)
    key_entities: List[str] = Field(default_factory=list)
    entity_count: int = 0


class CommunityDetails(BaseModel):
    """Детальная аналитика по сообществу со строгой типизацией."""
    community_id: int
    name: Optional[str] = None
    summary: Optional[str] = None

    # Базовая статистика
    node_count: int = 0
    edge_count: int = 0
    density: float = 0.0

    # Топология
    hubs: List[CommunityHub] = Field(default_factory=list)
    boundary_nodes: List[CommunityBoundaryNode] = Field(default_factory=list)

    # Семантика
    dominant_types: Dict[str, int] = Field(default_factory=dict)
    dominant_relations: Dict[str, int] = Field(default_factory=dict)

    # Источники
    document_count: int = 0
    documents: List[str] = Field(default_factory=list)

    # Состав
    nodes: List[CommunityNode] = Field(default_factory=list)
    edges: List[CommunityEdge] = Field(default_factory=list)
