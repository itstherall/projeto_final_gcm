
from decimal import Decimal

import pytest

from app.services.estoque_service import (
    DadosInvalidosError,
    EstoqueInsuficienteError,
    EstoqueService,
    ProdutoJaExisteError,
    ProdutoNaoEncontradoError,
)


@pytest.fixture
def service() -> EstoqueService:
    return EstoqueService()


# --- Cadastrar Produto ---


def test_cadastrar_produto_sucesso(service: EstoqueService) -> None:
    produto = service.cadastrar_produto(123, 59.90)

    assert produto.codigo == 123
    assert produto.preco == Decimal("59.90")
    assert produto.estoque == 0


def test_cadastrar_produto_com_estoque_inicial(service: EstoqueService) -> None:
    produto = service.cadastrar_produto(124, 59.90, estoque=20)

    assert produto.codigo == 124
    assert produto.estoque == 20
    assert service.buscar_produto(124).estoque == 20


def test_cadastrar_produto_com_estoque_inicial_zero(service: EstoqueService) -> None:
    produto = service.cadastrar_produto(125, 59.90, estoque=0)

    assert produto.estoque == 0


def test_cadastrar_produto_com_estoque_negativo_lanca_erro(
    service: EstoqueService,
) -> None:
    with pytest.raises(DadosInvalidosError):
        service.cadastrar_produto(126, 59.90, estoque=-5)

    with pytest.raises(ProdutoNaoEncontradoError):
        service.buscar_produto(126)


@pytest.mark.parametrize("estoque_invalido", [2.5, True, False])
def test_cadastrar_produto_com_estoque_nao_inteiro_lanca_erro(
    service: EstoqueService,
    estoque_invalido: object,
) -> None:
    with pytest.raises(DadosInvalidosError):
        service.cadastrar_produto(127, 59.90, estoque=estoque_invalido)


def test_cadastrar_produto_codigo_duplicado_lanca_erro(service: EstoqueService) -> None:
    service.cadastrar_produto(123, 59.90)

    with pytest.raises(ProdutoJaExisteError):
        service.cadastrar_produto(123, 79.90)


def test_cadastrar_produto_dados_invalidos_lanca_erro(service: EstoqueService) -> None:
    with pytest.raises(DadosInvalidosError):
        service.cadastrar_produto("123", 10.0)

    with pytest.raises(DadosInvalidosError):
        service.cadastrar_produto(123, -5.0)


# --- Consultar Estoque ---


def test_consultar_estoque_retorna_saldo_correto(service: EstoqueService) -> None:
    service.cadastrar_produto(123, 59.90)
    service.entrada_estoque(123, 15)

    produto = service.buscar_produto(123)

    assert produto.codigo == 123
    assert produto.estoque == 15


def test_consultar_estoque_produto_inexistente_lanca_erro(service: EstoqueService) -> None:
    with pytest.raises(ProdutoNaoEncontradoError):
        service.buscar_produto(999)


# --- Entrada de Estoque ---


def test_entrada_estoque_caso_normal(service: EstoqueService) -> None:
    service.cadastrar_produto(123, 59.90)

    produto = service.entrada_estoque(123, 10)
    assert produto.estoque == 10

    produto = service.entrada_estoque(123, 5)
    assert produto.estoque == 15


def test_entrada_estoque_produto_inexistente_lanca_erro(service: EstoqueService) -> None:
    with pytest.raises(ProdutoNaoEncontradoError):
        service.entrada_estoque(999, 10)


def test_entrada_estoque_quantidade_invalida_lanca_erro(service: EstoqueService) -> None:
    service.cadastrar_produto(123, 59.90)

    with pytest.raises(DadosInvalidosError):
        service.entrada_estoque(123, 0)

    with pytest.raises(DadosInvalidosError):
        service.entrada_estoque(123, 2.5)


# --- Saída de Estoque ---


def test_saida_estoque_caso_normal(service: EstoqueService) -> None:
    service.cadastrar_produto(123, 59.90)
    service.entrada_estoque(123, 10)

    produto = service.saida_estoque(123, 4)

    assert produto.estoque == 6


def test_saida_estoque_produto_inexistente_lanca_erro(service: EstoqueService) -> None:
    with pytest.raises(ProdutoNaoEncontradoError):
        service.saida_estoque(999, 3)


def test_saida_estoque_maior_que_disponivel_nao_altera_estoque(
    service: EstoqueService,
) -> None:
    service.cadastrar_produto(123, 59.90)
    service.entrada_estoque(123, 5)

    with pytest.raises(EstoqueInsuficienteError) as exc_info:
        service.saida_estoque(123, 8)

    assert str(exc_info.value) == "Estoque insuficiente para o produto 123"
    assert service.buscar_produto(123).estoque == 5


# --- Venda ---


def test_venda_baixa_estoque_e_calcula_total_corretamente(service: EstoqueService) -> None:
    service.cadastrar_produto(123, 59.90)
    service.cadastrar_produto(456, 69.90)
    service.entrada_estoque(123, 15)
    service.entrada_estoque(456, 8)

    resultado = service.realizar_venda(
        [
            {"codigo": 123, "quantidade": 2},
            {"codigo": 456, "quantidade": 1},
        ]
    )

    assert resultado["total"] == 189.70
    assert resultado["itens"] == [
        {"codigo": 123, "quantidade": 2, "subtotal": 119.80, "estoque": 13},
        {"codigo": 456, "quantidade": 1, "subtotal": 69.90, "estoque": 7},
    ]
    assert service.buscar_produto(123).estoque == 13
    assert service.buscar_produto(456).estoque == 7


def test_venda_com_produto_inexistente_nao_altera_estoque_de_nenhum_item(
    service: EstoqueService,
) -> None:
    service.cadastrar_produto(123, 59.90)
    service.entrada_estoque(123, 15)

    with pytest.raises(ProdutoNaoEncontradoError):
        service.realizar_venda(
            [
                {"codigo": 123, "quantidade": 2},
                {"codigo": 999, "quantidade": 1},
            ]
        )

    assert service.buscar_produto(123).estoque == 15


def test_venda_lista_vazia_ou_invalida_lanca_erro(service: EstoqueService) -> None:
    with pytest.raises(DadosInvalidosError):
        service.realizar_venda([])

    with pytest.raises(DadosInvalidosError):
        service.realizar_venda([{"codigo": 123, "quantidade": 1.5}])


def test_venda_com_estoque_insuficiente_nao_altera_estoque_de_nenhum_item(
    service: EstoqueService,
) -> None:
    service.cadastrar_produto(123, 59.90)
    service.cadastrar_produto(456, 69.90)
    service.entrada_estoque(123, 10)
    service.entrada_estoque(456, 3)

    with pytest.raises(EstoqueInsuficienteError) as exc_info:
        service.realizar_venda(
            [
                {"codigo": 123, "quantidade": 2},
                {"codigo": 456, "quantidade": 5},
            ]
        )

    assert str(exc_info.value) == "Estoque insuficiente para o produto 456"
    assert service.buscar_produto(123).estoque == 10
    assert service.buscar_produto(456).estoque == 3


# --- Validação de Valores Inválidos (Bug 2) ---


def test_cadastrar_produto_preco_negativo_nao_cadastra_produto(
    service: EstoqueService,
) -> None:
    with pytest.raises(DadosInvalidosError):
        service.cadastrar_produto(701, -0.01)

    with pytest.raises(ProdutoNaoEncontradoError):
        service.buscar_produto(701)


def test_cadastrar_produto_preco_zero_permitido(service: EstoqueService) -> None:
    produto = service.cadastrar_produto(702, 0.0)
    assert produto.preco == Decimal("0.0")


def test_entrada_saida_e_venda_quantidade_nao_positiva_nao_alteram_estoque(
    service: EstoqueService,
) -> None:
    service.cadastrar_produto(703, 40.00)
    service.entrada_estoque(703, 10)

    for qtd_invalida in (0, -3):
        with pytest.raises(DadosInvalidosError):
            service.entrada_estoque(703, qtd_invalida)
        assert service.buscar_produto(703).estoque == 10

        with pytest.raises(DadosInvalidosError):
            service.saida_estoque(703, qtd_invalida)
        assert service.buscar_produto(703).estoque == 10

        with pytest.raises(DadosInvalidosError):
            service.realizar_venda([{"codigo": 703, "quantidade": qtd_invalida}])
        assert service.buscar_produto(703).estoque == 10


# --- Produto Destaque e Tipos (v1.1) ---


def test_cadastrar_produto_tipos_e_popularidade_inicial(
    service: EstoqueService,
) -> None:
    normal = service.cadastrar_produto(101, 25.00)
    destaque = service.cadastrar_produto(102, 80.00, tipo="DESTAQUE")
    importado = service.cadastrar_produto(103, 150.00, tipo="IMPORTADO")

    assert normal.tipo == "NORMAL"
    assert normal.popularidade is None

    assert destaque.tipo == "DESTAQUE"
    assert destaque.popularidade == 10

    assert importado.tipo == "IMPORTADO"
    assert importado.popularidade is None


def test_cadastrar_produto_tipo_invalido_lanca_erro(
    service: EstoqueService,
) -> None:
    with pytest.raises(DadosInvalidosError):
        service.cadastrar_produto(104, 30.00, tipo="PROMOCIONAL")


def test_venda_incrementa_popularidade_produto_destaque(
    service: EstoqueService,
) -> None:
    service.cadastrar_produto(201, 50.00, tipo="DESTAQUE")
    service.cadastrar_produto(202, 20.00, tipo="NORMAL")
    service.entrada_estoque(201, 100)
    service.entrada_estoque(202, 100)

    # Venda de 54 unidades -> +5 pontos (10 + 5 = 15)
    service.realizar_venda(
        [
            {"codigo": 201, "quantidade": 54},
            {"codigo": 202, "quantidade": 30},
        ]
    )
    assert service.buscar_produto(201).popularidade == 15
    assert service.buscar_produto(202).popularidade is None

    # Venda abaixo de 10 unidades -> +0 pontos (mantém 15)
    service.realizar_venda([{"codigo": 201, "quantidade": 9}])
    assert service.buscar_produto(201).popularidade == 15


# --- Produto Importado e Reajuste (v1.1) ---


def test_reajuste_aplica_apenas_aos_produtos_importados(
    service: EstoqueService,
) -> None:
    service.cadastrar_produto(401, 100.00, tipo="NORMAL")
    service.cadastrar_produto(402, 150.00, tipo="DESTAQUE")
    service.cadastrar_produto(403, 200.00, tipo="IMPORTADO")
    service.cadastrar_produto(404, 50.00, tipo="IMPORTADO")

    atualizados = service.reajustar_produtos_importados(10.5)

    assert len(atualizados) == 2
    assert service.buscar_produto(401).preco == Decimal("100.00")
    assert service.buscar_produto(402).preco == Decimal("150.00")
    assert service.buscar_produto(403).preco == Decimal("221.00")
    assert service.buscar_produto(404).preco == Decimal("55.25")


def test_reajuste_taxa_invalida_lanca_erro(service: EstoqueService) -> None:
    with pytest.raises(DadosInvalidosError):
        service.reajustar_produtos_importados("10.5")
