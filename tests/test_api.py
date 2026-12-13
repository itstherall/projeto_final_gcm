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
>>>>>>> a25ecf5752b723b3afe9d2276226acfd07d8c169
