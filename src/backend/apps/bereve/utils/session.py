from aiohttp import ClientSession, ClientTimeout, TCPConnector
from aiohttp.client_exceptions import ClientResponseError, ClientConnectorDNSError
from aiohttp.resolver import AsyncResolver
from aiohttp_retry import RetryClient, ExponentialRetry
from apps.trading.utils.output import print_msg

connector = None
session = None


async def get_aiohttp_connector():
    global connector
    if connector and connector.closed:
        print_msg('Global connector is closed, creating a new one')
        connector = None
    if not connector:
        connector = TCPConnector(
            resolver=AsyncResolver(),
            use_dns_cache=True,
            ttl_dns_cache=300,
            keepalive_timeout=300,
            enable_cleanup_closed=True,
        )
        print_msg('Created global aiohttp connector')
    return connector


async def get_aiohttp_session(retry=True):
    global session
    if not session:
        client_session = ClientSession(
            connector=await get_aiohttp_connector(),
            connector_owner=True,
            timeout=ClientTimeout(total=0 if retry else 10)
        )
        if retry:
            session = RetryClient(
                raise_for_status=False,
                client_session=client_session,
                retry_options=ExponentialRetry(
                    attempts=5,
                    exceptions={
                        ClientResponseError,
                        ClientConnectorDNSError,
                    }
                )
            )
        else:
            session = client_session
        print_msg('Created global aiohttp session')
    return session


async def close_aiohttp_session():
    global session, connector
    if session:
        await session.close()
        session = None
        print_msg('Closed global aiohttp session')
    if connector:
        await connector.close()
        connector = None
        print_msg('Closed global aiohttp connector')