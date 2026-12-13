from decimal import Decimal
from app.services.estoque_service import (
    DadosInvalidosError,
    EstoqueInsuficienteError,
    EstoqueService,
    ProdutoJaExisteError,
    ProdutoNaoEncontradoError,
)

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
<<<<<<< HEAD

    assert str(exc_info.value) == "Estoque insuficiente para o produto 123"
    assert service.buscar_produto(123).estoque == 5

=======

    assert str(exc_info.value) == "Estoque insuficiente para o produto 123"
    assert service.buscar_produto(123).estoque == 5
>>>>>>> a25ecf5752b723b3afe9d2276226acfd07d8c169


# --- Venda ---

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
    service: EstoqueService) -> None:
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