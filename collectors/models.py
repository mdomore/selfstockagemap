from dataclasses import asdict, dataclass


@dataclass
class Centre:
    brand: str
    name: str
    address: str
    city: str
    postal_code: str
    lat: float
    lon: float
    url: str = ""

    def to_dict(self) -> dict:
        return asdict(self)

    @property
    def key(self) -> str:
        return f"{self.brand}|{self.lat:.5f}|{self.lon:.5f}"
