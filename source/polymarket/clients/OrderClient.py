import json
from dataclasses import dataclass
from typing import Protocol, runtime_checkable

from py_clob_client.client import ClobClient
from py_clob_client.clob_types import OrderType, OrderArgs
from py_order_utils.model import SignedOrder

from source.polymarket.client import client as poly_client


@dataclass
class OrderResponse:
    error_msg: str
    making_amount: str
    order_id: str
    status: str
    success: bool
    taking_amount: str
    transactions_hashes: list[str]


@runtime_checkable
class OrderClientProtocol(Protocol):
    def create_order(self,
                     order_args: OrderArgs) -> SignedOrder:
        ...

    def post_order(self,
                   order: SignedOrder,
                   order_type: OrderType) -> OrderResponse:
        ...


class OrderClient(OrderClientProtocol):
    def __init__(self, client: ClobClient = poly_client):
        self.client = client

    def create_order(self,
                     order_args: OrderArgs) -> SignedOrder:
        order = self.client.create_order(order_args=order_args)
        return order

    def post_order(self,
                   order: SignedOrder,
                   order_type: OrderType) -> OrderResponse:
        response = self.client.post_order(order=order,
                                          orderType=order_type)
        
        # Manejar tanto dict como string JSON
        if isinstance(response, dict):
            response_dict = response
        else:
            response_dict = json.loads(response)
            
        order_response = OrderResponse(
            error_msg=response_dict.get('errorMsg', ''),
            making_amount=response_dict.get('makingAmount', ''),
            order_id=response_dict.get('orderID', ''),
            status=response_dict.get('status', ''),
            success=response_dict.get('success', False),
            taking_amount=response_dict.get('takingAmount', ''),
            transactions_hashes=response_dict.get('transactionsHashes', [])
        )
        return order_response
