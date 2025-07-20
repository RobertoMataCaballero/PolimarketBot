"""Mock implementation of OrderClient for testing purposes."""
from py_clob_client.clob_types import OrderArgs, OrderType
from py_order_utils.model import SignedOrder, Order

from source.polymarket.clients.OrderClient import OrderClientProtocol, OrderResponse


class OrderClientMock(OrderClientProtocol):
    """Mock implementation of OrderClient for testing purposes."""
    def __init__(self):
        self.orders: list[OrderArgs] = []

    def create_order(self,
                     order_args: OrderArgs) -> SignedOrder:
        self.orders.append(order_args)
        order = Order(
            salt=123456789,
            maker="0x0000000000000000000000000000000000000001",
            signer="0x0000000000000000000000000000000000000002",
            taker="0x0000000000000000000000000000000000000003",
            tokenId=42,
            makerAmount=1000,
            takerAmount=950,
            expiration=9999999999,
            nonce=1,
            feeRateBps=10,
            side=0,  # 0 for BUY, 1 for SELL
            signatureType=1
        )
        signed_order = SignedOrder(
            order=order,
            signature="mock_signature",
        )
        return signed_order

    def post_order(self,
                   order: SignedOrder,
                   order_type: OrderType) -> OrderResponse:
        response = self.order_response()
        return response

    @staticmethod
    def order_response():
        response = OrderResponse(
            error_msg="",
            making_amount="1000",
            order_id="mock_order_id",
            status="success",
            success=True,
            taking_amount="950",
            transactions_hashes=["0x123456789abcdef"]
        )
        return response
