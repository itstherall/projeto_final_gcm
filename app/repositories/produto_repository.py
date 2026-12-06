from dataclasses import dataclass
from decimal import Decimal
from typing import Dict, Optional, List

TIPOS_PRODUTO_VALIDOS = ("NORMAL", "DESTAQUE", "IMPORTADO")


@dataclass
class Produto:
    codigo: int
    preco: Decimal
    estoque: int = 0
    tipo: str = "NORMAL"
    popularidade: Optional[int] = None

    def __post_init__(self) -> None:
        if self.tipo == "DESTAQUE" and self.popularidade is None:
            self.popularidade = 10

    def to_dict(self) -> dict:
        dados = {
            "codigo": self.codigo,
            "preco": float(self.preco),
            "estoque": self.estoque,
            "tipo": self.tipo,
        }
        if self.tipo == "DESTAQUE":
            dados["popularidade"] = self.popularidade
        return dados


class ProdutoRepository:
    def __init__(self) -> None:
        self._produtos: Dict[int, Produto] = {}

    def existe(self, codigo: int) -> bool:
        return codigo in self._produtos

    def buscar_por_codigo(self, codigo: int) -> Optional[Produto]:
        return self._produtos.get(codigo)

    def salvar(self, produto: Produto) -> Produto:
        self._produtos[produto.codigo] = produto
        return produto

    def listar_todos(self) -> List[Produto]:
        return list(self._produtos.values())