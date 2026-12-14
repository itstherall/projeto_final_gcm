from flask import Flask
import pytest

from app.api.estoque_routes import create_estoque_blueprint
from app.services.estoque_service import EstoqueService


@pytest.fixture
def client():
    app = Flask(__name__)
    app.register_blueprint(create_estoque_blueprint(EstoqueService()))
    app.config["TESTING"] = True
    with app.test_client() as test_client:
        yield test_client


def test_api_saida_estoque_insuficiente_retorna_409(client) -> None:
    client.post("/loja/produto", json={"codigo": 123, "preco": 59.90})
    client.put("/loja/produto/123/entrada", json={"quantidade": 5})

    resp = client.put("/loja/produto/123/saida", json={"quantidade": 8})
    assert resp.status_code == 409
    assert resp.get_json() == {"erro": "Estoque insuficiente para o produto 123"}

    estoque_resp = client.get("/loja/produto/123/estoque")
    assert estoque_resp.get_json()["estoque"] == 5


def test_api_venda_estoque_insuficiente_retorna_409_e_preserva_estoques(client) -> None:
    client.post("/loja/produto", json={"codigo": 123, "preco": 59.90})
    client.post("/loja/produto", json={"codigo": 456, "preco": 69.90})
    client.put("/loja/produto/123/entrada", json={"quantidade": 10})
    client.put("/loja/produto/456/entrada", json={"quantidade": 3})

    resp = client.post(
        "/loja/venda",
        json={
            "itens": [
                {"codigo": 123, "quantidade": 2},
                {"codigo": 456, "quantidade": 5},
            ]
        },
    )
    assert resp.status_code == 409
    assert resp.get_json() == {"erro": "Estoque insuficiente para o produto 456"}

    assert client.get("/loja/produto/123/estoque").get_json()["estoque"] == 10
    assert client.get("/loja/produto/456/estoque").get_json()["estoque"] == 3

def test_api_valores_invalidos_retornam_400_sem_alterar_dados(client) -> None:
    # Preço negativo no cadastro -> 400 e produto não existe (404 na consulta)
    resp_cadastro = client.post("/loja/produto", json={"codigo": 801, "preco": -15.0})
    assert resp_cadastro.status_code == 400
    assert client.get("/loja/produto/801/estoque").status_code == 404

    # Produto válido com estoque inicial 10
    client.post("/loja/produto", json={"codigo": 802, "preco": 30.0})
    client.put("/loja/produto/802/entrada", json={"quantidade": 10})

    # Entrada, saída e venda com quantidade <= 0 -> 400 e estoque permanece 10
    for qtd in (0, -2):
        assert client.put("/loja/produto/802/entrada", json={"quantidade": qtd}).status_code == 400
        assert client.put("/loja/produto/802/saida", json={"quantidade": qtd}).status_code == 400
        assert (
            client.post(
                "/loja/venda", json={"itens": [{"codigo": 802, "quantidade": qtd}]}
            ).status_code == 400
        )
        assert client.get("/loja/produto/802/estoque").get_json()["estoque"] == 10


def test_api_produto_destaque_cadastro_e_popularidade(client) -> None:
    resp_cadastro = client.post(
        "/loja/produto",
        json={"codigo": 301, "preco": 99.90, "tipo": "DESTAQUE"},
    )
    assert resp_cadastro.status_code == 201
    body = resp_cadastro.get_json()
    assert body["tipo"] == "DESTAQUE"
    assert body["popularidade"] == 10

    client.put("/loja/produto/301/entrada", json={"quantidade": 60})
    resp_venda = client.post(
        "/loja/venda",
        json={"itens": [{"codigo": 301, "quantidade": 54}]},
    )
    assert resp_venda.status_code == 201


def test_api_reajuste_produtos_importados_retorna_200(client) -> None:
    client.post("/loja/produto", json={"codigo": 501, "preco": 100.00, "tipo": "NORMAL"})
    client.post("/loja/produto", json={"codigo": 502, "preco": 200.00, "tipo": "IMPORTADO"})

    resp = client.put("/loja/produto/reajuste", json={"taxa": 10.5})
    assert resp.status_code == 200

    dados = resp.get_json()
    assert len(dados) == 1
    assert dados[0]["codigo"] == 502
    assert dados[0]["tipo"] == "IMPORTADO"
    assert dados[0]["preco"] == 221.0

def test_api_cadastrar_produto_com_estoque_inicial(client) -> None:
    # Cadastro com estoque inicial informado -> 201
    resp_com_estoque = client.post(
        "/loja/produto",
        json={"codigo": 601, "preco": 59.90, "tipo": "NORMAL", "estoque": 20},
    )
    assert resp_com_estoque.status_code == 201
    assert resp_com_estoque.get_json()["estoque"] == 20

    # Cadastro sem informar estoque -> 201 com estoque 0
    resp_sem_estoque = client.post(
        "/loja/produto",
        json={"codigo": 602, "preco": 39.90},
    )
    assert resp_sem_estoque.status_code == 201
    assert resp_sem_estoque.get_json()["estoque"] == 0

    # Cadastro com estoque inicial negativo -> 400 e produto não cadastrado
    resp_negativo = client.post(
        "/loja/produto",
        json={"codigo": 603, "preco": 49.90, "estoque": -5},
    )
    assert resp_negativo.status_code == 400
    assert client.get("/loja/produto/603/estoque").status_code == 404