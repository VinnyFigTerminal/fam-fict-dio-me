import json
import unittest
from unittest.mock import patch
from botocore.exceptions import ClientError

with patch.dict("os.environ", TABLE="teste"), patch("boto3.resource"):
    import app


class TestFarmacia(unittest.TestCase):
    def setUp(self):
        self.db = app.table
        self.db.reset_mock(side_effect=True)

    def reservar(self, sku="algodao"):
        return app.handler({"routeKey": "POST /reservas/{sku}",
                            "pathParameters": {"sku": sku}}, None)

    def test_inicio(self):
        self.assertIn("FarmaVila", app.handler({"routeKey": "GET /"}, None)["body"])

    def test_catalogo(self):
        self.db.get_item.side_effect = [{}, {"Item": {"estoque": 0}}, {}]
        dados = json.loads(app.handler({"routeKey": "GET /produtos"}, None)["body"])
        self.assertEqual([p["estoque"] for p in dados], [10, 0, 10])

    def test_reserva(self):
        self.db.update_item.return_value = {"Attributes": {"estoque": 9}}
        self.assertEqual(json.loads(self.reservar()["body"])["estoque"], 9)
        self.assertIn("ConditionExpression", self.db.update_item.call_args.kwargs)

    def test_esgotado(self):
        self.db.update_item.side_effect = ClientError(
            {"Error": {"Code": "ConditionalCheckFailedException"}}, "UpdateItem")
        self.assertEqual(self.reservar()["statusCode"], 409)

    def test_invalido(self):
        self.assertEqual(self.reservar("outro")["statusCode"], 404)
        self.db.update_item.assert_not_called()
