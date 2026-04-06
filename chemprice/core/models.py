from __future__ import annotations
from dataclasses import dataclass, field, asdict
from typing import Any


_VALID_STATUSES = {"success", "error", "partial"}


@dataclass
class AgentResponse:
    status: str
    confidence: float
    explanation: list[str] = field(default_factory=list)
    payload: dict = field(default_factory=dict)
    errors: list[str] = field(default_factory=list)

    def __post_init__(self):
        if self.status not in _VALID_STATUSES:
            raise ValueError(f"status must be one of {_VALID_STATUSES}, got {self.status!r}")
        if not 0.0 <= self.confidence <= 1.0:
            raise ValueError(f"confidence must be 0.0-1.0, got {self.confidence}")

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "AgentResponse":
        return cls(
            status=data["status"],
            confidence=data["confidence"],
            explanation=data.get("explanation", []),
            payload=data.get("payload", {}),
            errors=data.get("errors", []),
        )


@dataclass
class NormalizedProduct:
    canonical_name: str
    cas_number: str | None = None
    synonyms_en: list[str] = field(default_factory=list)
    synonyms_cn: list[str] = field(default_factory=list)
    quality_constraints: dict = field(default_factory=dict)
    packaging: str | None = None
    volume: dict | None = None
    delivery_terms: str | None = None
    application: str | None = None
    ambiguity_flags: list[str] = field(default_factory=list)
    search_terms_en: list[str] = field(default_factory=list)
    search_terms_cn: list[str] = field(default_factory=list)
    benchmark_search_terms: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "NormalizedProduct":
        return cls(**{k: v for k, v in data.items() if k in cls.__dataclass_fields__})


@dataclass
class SupplierOffer:
    supplier_name_en: str
    source_url: str
    source_platform: str
    supplier_name_cn: str | None = None
    supplier_type: str = "unknown"  # manufacturer/trader/distributor/mixed/unknown
    manufacturer_score: float = 0.0
    trust_score: float = 0.0
    province: str | None = None
    website: str | None = None
    certifications: list[str] = field(default_factory=list)
    evidence: list[str] = field(default_factory=list)
    raw_price_text: str = ""
    price_usd_per_ton: float | None = None
    price_currency: str = "USD"
    incoterms: str | None = None
    port: str | None = None
    moq_tons: float | None = None
    packaging: str | None = None
    lead_time_days: int | None = None
    quote_date: str | None = None
    price_type: str = "unknown"  # confirmed/indicative/unknown
    has_coa: bool = False
    coa_url: str | None = None
    has_msds: bool = False
    msds_url: str | None = None

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "SupplierOffer":
        return cls(**{k: v for k, v in data.items() if k in cls.__dataclass_fields__})


@dataclass
class MarketBenchmark:
    source: str
    data_date: str
    price_cny_per_ton: float | None = None
    price_usd_per_ton: float | None = None
    trend_30d: str | None = None
    trend_percent: float | None = None
    notes: str | None = None

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "MarketBenchmark":
        return cls(**{k: v for k, v in data.items() if k in cls.__dataclass_fields__})


@dataclass
class OfferVerdict:
    supplier_ref: str
    relevance_score: float
    decision: str  # accept/review/reject
    confidence_adjustment: float
    notes: str = ""

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "OfferVerdict":
        return cls(**{k: v for k, v in data.items() if k in cls.__dataclass_fields__})


@dataclass
class RankedOffer:
    rank: int
    supplier_name: str
    supplier_type: str
    price_usd_per_ton: float
    offer_score: float
    source_url: str
    incoterms: str | None = None
    port: str | None = None
    moq_tons: float | None = None
    has_coa: bool = False
    has_msds: bool = False
    trust_score: float = 0.0

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "RankedOffer":
        return cls(**{k: v for k, v in data.items() if k in cls.__dataclass_fields__})


@dataclass
class PriceBand:
    low: float
    high: float
    working: float
    currency: str = "USD"
    unit: str = "metric ton"
    basis: str = "FOB China ports"

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "PriceBand":
        return cls(**{k: v for k, v in data.items() if k in cls.__dataclass_fields__})
