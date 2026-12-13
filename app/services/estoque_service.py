
from decimal import Decimal, ROUND_HALF_UP
from typing import Optional, Dict, List

from app.repositories.produto_repository import (
    Produto,
    ProdutoRepository,
    TIPOS_PRODUTO_VALIDOS,
)


class DadosInvalidosError(ValueError):
    """Lançada quando algum campo obrigatório está ausente ou tem tipo/valor inválido."""


class ProdutoJaExisteError(Exception):
    """Lançada ao tentar cadastrar um produto com código já existente."""


class ProdutoNaoEncontradoError(Exception):
    """Lançada quando um produto não é encontrado no repositório."""


class EstoqueInsuficienteError(Exception):
    """Lançada quando não há estoque suficiente para a operação."""


class EstoqueService:
    def __init__(self, repository: Optional[ProdutoRepository] = None) -> None:
        self._repository = repository if repository is not None else ProdutoRepository()

    def cadastrar_produto(
        self,
        codigo: object,
        preco: object,
        tipo: object = "NORMAL",
        estoque: object = 0
    ) -> Produto:
        if not isinstance(codigo, int) or isinstance(codigo, bool):
            raise DadosInvalidosError("O campo 'codigo' deve ser um número inteiro.")

        if isinstance(preco, bool) or not isinstance(preco, (int, float, Decimal)):
            raise DadosInvalidosError("O campo 'preco' deve ser um número decimal válido.")

        preco_decimal = preco if isinstance(preco, Decimal) else Decimal(str(preco))
        if not preco_decimal.is_finite():
            raise DadosInvalidosError("O campo 'preco' deve ser um número decimal válido.")

        if preco_decimal < 0:
            raise DadosInvalidosError("O campo 'preco' não pode ser negativo.")

        if not isinstance(tipo, str) or tipo not in TIPOS_PRODUTO_VALIDOS:
            raise DadosInvalidosError(
                "O tipo do produto deve ser NORMAL, DESTAQUE ou IMPORTADO."
            )

        if not isinstance(estoque, int) or isinstance(estoque, bool):
            raise DadosInvalidosError(
                "O campo 'estoque' deve ser um número inteiro."
            )

        if estoque < 0:
            raise DadosInvalidosError(
                "O campo 'estoque' não pode ser negativo."
            )

        if self._repository.existe(codigo):
            raise ProdutoJaExisteError(f"Já existe produto com o código {codigo}.")

        produto = Produto(
            codigo=codigo,
            preco=preco_decimal,
            estoque=estoque,
            tipo=tipo
        )

        return self._repository.salvar(produto)

    # BUSCA PRODUTO:
    def buscar_produto(self, codigo: object) -> Produto:
        if not isinstance(codigo, int) or isinstance(codigo, bool):
            raise DadosInvalidosError("O campo 'codigo' deve ser um número inteiro.")

        produto = self._repository.buscar_por_codigo(codigo)
        if produto is None:
            raise ProdutoNaoEncontradoError("Produto não encontrado.")

        return produto

    # ENTRADA PRODUTO:
    def entrada_estoque(self, codigo: object, quantidade: object) -> Produto:
        # Validação dos campos 'codigo' e 'quantidade':
        if not isinstance(codigo, int) or isinstance(codigo, bool):
            raise DadosInvalidosError("O campo 'codigo' deve ser um número inteiro.")

        if not isinstance(quantidade, int) or isinstance(quantidade, bool):
            raise DadosInvalidosError("O campo 'quantidade' deve ser um número inteiro.")

        if quantidade <= 0:
            raise DadosInvalidosError("O campo 'quantidade' deve ser maior que zero.")

        produto = self._repository.buscar_por_codigo(codigo)

        if produto is None:
            raise ProdutoNaoEncontradoError(f"Produto com código {codigo} não encontrado.")

        produto.estoque += quantidade
        return self._repository.salvar(produto)

    # SAIDA PRODUTO:
    def saida_estoque(self, codigo: object, quantidade: object) -> Produto:
        if not isinstance(codigo, int) or isinstance(codigo, bool):
            raise DadosInvalidosError("O código deve ser um número inteiro.")

        if not isinstance(quantidade, int) or isinstance(quantidade, bool):
            raise DadosInvalidosError("A quantidade deve ser um número inteiro.")

        if quantidade <= 0:
            raise DadosInvalidosError("O campo 'quantidade' deve ser maior que zero.")

        produto = self.buscar_produto(codigo)

        if produto.estoque < quantidade:
            raise EstoqueInsuficienteError(
                f"Estoque insuficiente para o produto {codigo}"
            )

        produto.estoque -= quantidade

        return self._repository.salvar(produto)

    # REALIZAÇÃO DE VENDA:
    def realizar_venda(self, itens: object) -> dict:
        if not isinstance(itens, list) or len(itens) == 0:
            raise DadosInvalidosError("O campo 'itens' deve ser uma lista não vazia.")

        itens_validados = []
        for item in itens:
            if not isinstance(item, dict):
                raise DadosInvalidosError("Cada item da venda deve ser um objeto JSON válido.")

            if "codigo" not in item or "quantidade" not in item:
                raise DadosInvalidosError(
                    "Cada item deve conter os campos 'codigo' e 'quantidade'."
                )

            codigo = item["codigo"]
            quantidade = item["quantidade"]

            if not isinstance(codigo, int) or isinstance(codigo, bool):
                raise DadosInvalidosError("O campo 'codigo' deve ser um número inteiro.")

            if not isinstance(quantidade, int) or isinstance(quantidade, bool):
                raise DadosInvalidosError("O campo 'quantidade' deve ser um número inteiro.")

            if quantidade <= 0:
                raise DadosInvalidosError("O campo 'quantidade' deve ser maior que zero.")

            itens_validados.append((codigo, quantidade))

        produtos_por_codigo = {}
        for codigo, _ in itens_validados:
            if codigo not in produtos_por_codigo:
                produto = self._repository.buscar_por_codigo(codigo)
                if produto is None:
                    raise ProdutoNaoEncontradoError(
                        f"Produto com código {codigo} não encontrado."
                    )
                produtos_por_codigo[codigo] = produto

        quantidades_por_codigo: Dict[int, int] = {}
        for codigo, quantidade in itens_validados:
            quantidades_por_codigo[codigo] = (
                quantidades_por_codigo.get(codigo, 0) + quantidade
            )

        for codigo, quantidade_total in quantidades_por_codigo.items():
            produto = produtos_por_codigo[codigo]
            if produto.estoque < quantidade_total:
                raise EstoqueInsuficienteError(
                    f"Estoque insuficiente para o produto {codigo}"
                )

        total = Decimal("0")
        itens_resposta = []
        for codigo, quantidade in itens_validados:
            produto = produtos_por_codigo[codigo]
            produto.estoque -= quantidade
            self._repository.salvar(produto)
            subtotal = produto.preco * quantidade
            total += subtotal
            itens_resposta.append({
                "codigo": produto.codigo,
                "quantidade": quantidade,
                "subtotal": float(subtotal),
                "estoque": produto.estoque,
            })

        for codigo, quantidade_total in quantidades_por_codigo.items():
            produto = produtos_por_codigo[codigo]
            if produto.tipo == "DESTAQUE":
                pontos_ganhos = quantidade_total // 10
                produto.popularidade = (produto.popularidade or 10) + pontos_ganhos
                self._repository.salvar(produto)

        return {
            "total": float(total),
            "itens": itens_resposta,
        }

    # REAJUSTE DE PRODUTOS IMPORTADOS:
    def reajustar_produtos_importados(self, taxa: object) -> List[Produto]:
        if isinstance(taxa, bool) or not isinstance(taxa, (int, float, Decimal)):
            raise DadosInvalidosError("O campo 'taxa' deve ser um número decimal válido.")

        taxa_decimal = taxa if isinstance(taxa, Decimal) else Decimal(str(taxa))
        if not taxa_decimal.is_finite() or taxa_decimal <= Decimal("-100"):
            raise DadosInvalidosError("O campo 'taxa' deve ser um número decimal válido.")

        fator = Decimal("1") + (taxa_decimal / Decimal("100"))
        importados_atualizados: List[Produto] = []

        for produto in self._repository.listar_todos():
            if produto.tipo == "IMPORTADO":
                produto.preco = (produto.preco * fator).quantize(
                    Decimal("0.01"), rounding=ROUND_HALF_UP
                )
                self._repository.salvar(produto)
                importados_atualizados.append(produto)

        return importados_atualizados