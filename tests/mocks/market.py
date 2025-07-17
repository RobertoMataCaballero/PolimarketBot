from source.polymarket.models.market import Market
from tests.mocks.poly_token import TokenMocks


class MarketMocks:
    @staticmethod
    def market():
        market = Market(
            closed=False,
            condition_id='0xf003e34b69ddc02617b700bc1c75eb93e9ba94a7c1583016443a5b201f16287a',
            event_id='29804',
            market_id='557084',
            mini_name='',
            name='Bitcoin Up or Down - July 17, 5PM ET',
            slug='bitcoin-up-or-down-july-17-5pm-et',
            tokens=[
                TokenMocks.up_token(),
                TokenMocks.down_token()
            ]
        )
        return market

    @staticmethod
    def market_multiple():
        market = Market(
            closed=False,
            condition_id='0x1aac6d93dd9c6dcd7300e6fed9b68592e139a3d4715b3ea13f05fff603e9139f',
            event_id='32740',
            market_id='564130',
            mini_name='119–120k',
            name='Will the price of Bitcoin be between $119K and $120K on July 17 at 5PM ET?',
            slug='will-the-price-of-bitcoin-be-between-119k-and-120k-on-july-17-at-5pm-et',
            tokens=[
                TokenMocks.winner_token(),
                TokenMocks.loser_token()
            ]
        )
        return market
