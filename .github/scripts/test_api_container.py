import json
import sys
import urllib.error
import urllib.request

BASE_URL = "http://127.0.0.1:5000"


def request_json(method: str, path: str, payload: dict | None = None) -> tuple[int, dict]:
    url = f"{BASE_URL}{path}"
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    headers = {"Content-Type": "application/json"} if payload is not None else {}
    req = urllib.request.Request(url, data=data, headers=headers, method=method)

    try:
        with urllib.request.urlopen(req, timeout=5) as resp:
            body = resp.read().decode("utf-8")
            return resp.status, json.loads(body) if body else {}
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8")
        return exc.code, json.loads(body) if body else {}


def main() -> None:
    # 1. POST /loja/produto - Cadastrar produto
    status, body = request_json("POST", "/loja/produto", {"codigo": 1001, "preco": 50.0})
    assert status == 201, f"Esperado 201 ao cadastrar produto, obtido {status}: {body}"
    assert body["codigo"] == 1001 and body["estoque"] == 0, f"Payload inesperado: {body}"

    # 2. GET /loja/produto/<codigo>/estoque - Consultar estoque (existente e inexistente)
    status, body = request_json("GET", "/loja/produto/1001/estoque")
    assert status == 200, f"Esperado 200 ao consultar estoque, obtido {status}: {body}"
    assert body["estoque"] == 0, f"Esperado estoque 0, obtido {body}"

    status_404, _ = request_json("GET", "/loja/produto/9999/estoque")
    assert status_404 == 404, f"Esperado 404 para produto inexistente, obtido {status_404}"

    # 3. PUT /loja/produto/<codigo>/entrada - Entrada de estoque
    status, body = request_json("PUT", "/loja/produto/1001/entrada", {"quantidade": 10})
    assert status == 200, f"Esperado 200 na entrada de estoque, obtido {status}: {body}"
    assert body["estoque"] == 10, f"Esperado estoque 10, obtido {body}"

    # 4. PUT /loja/produto/<codigo>/saida - Saída de estoque (sucesso e 409)
    status, body = request_json("PUT", "/loja/produto/1001/saida", {"quantidade": 4})
    assert status == 200, f"Esperado 200 na saída de estoque, obtido {status}: {body}"
    assert body["estoque"] == 6, f"Esperado estoque 6, obtido {body}"

    status_409, _ = request_json("PUT", "/loja/produto/1001/saida", {"quantidade": 20})
    assert status_409 == 409, f"Esperado 409 para saldo insuficiente, obtido {status_409}"

    # 5. POST /loja/venda - Realizar venda e validar baixa no estoque
    status, body = request_json(
        "POST",
        "/loja/venda",
        {"itens": [{"codigo": 1001, "quantidade": 2}]},
    )
    assert status == 201, f"Esperado 201 ao realizar venda, obtido {status}: {body}"
    assert body["total"] == 100.0, f"Esperado total 100.0, obtido {body}"

    status, body = request_json("GET", "/loja/produto/1001/estoque")
    assert status == 200 and body["estoque"] == 4, f"Esperado estoque final 4, obtido {body}"

    print("Todos os testes da API REST contra o container Docker passaram com sucesso!")


if __name__ == "__main__":
    try:
        main()
    except AssertionError as err:
        print(f"FALHA NO TESTE DE API: {err}", file=sys.stderr)
        sys.exit(1)