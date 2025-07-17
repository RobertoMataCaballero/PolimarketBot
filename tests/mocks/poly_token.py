"""Mock module for generating Token instances used in tests."""
from source.polymarket.models.token import Token


class TokenMocks:
    """Mock class for generating Token instances used in tests."""

    @staticmethod
    def up_token():
        """Generates a token that is actively trading and is the favourite."""
        token = Token(
            token_id='107115001076343400219946645771307895125973561882003992782595950691565347987168',
            name='Up',
            price=0.40,
            winner=False
        )
        return token

    @staticmethod
    def down_token():
        """Generates a token that is actively trading and is not the favourite."""
        token = Token(
            token_id='18378565001420944952074338353514577536836192642965169214743403092975462904672',
            name='Down',
            price=0.60,
            winner=False
        )
        return token

    @staticmethod
    def winner_token():
        """Generates a token that is the winner."""
        token = Token(
            token_id='107115001076343400219946645771307895125973561882003992782595950691565347987168',
            name='Up',
            price=1.0,
            winner=True
        )
        return token

    @staticmethod
    def loser_token():
        """Generates a token that is not the winner."""
        token = Token(
            token_id='18378565001420944952074338353514577536836192642965169214743403092975462904672',
            name='Down',
            price=0.0,
            winner=False
        )
        return token
