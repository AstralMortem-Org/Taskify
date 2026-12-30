from shared.application.handlers import QueryHandler
from users.application.ports.oauth import IOAuthClient
from users.application.ports.tokens import ITokens
from users.application.queries import GetOAuthUrlQuery, OAuthUrlResultDTO


class GetOAuthUrlQueryHandler(QueryHandler[GetOAuthUrlQuery, OAuthUrlResultDTO]):
    def __init__(self, tokens: ITokens, client: IOAuthClient):
        self._tokens = tokens
        self._client = client

    async def handle(self, query: GetOAuthUrlQuery) -> OAuthUrlResultDTO:
        state = self._tokens.create_oauth_state()
        return OAuthUrlResultDTO(
            authorization_url=await self._client.get_authorization_url(state),
            state=state,
        )
