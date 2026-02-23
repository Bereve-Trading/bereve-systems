import orjson

from ninja import NinjaAPI, Swagger
from ninja.parser import Parser
from ninja.renderers import BaseRenderer
from apps.api.charts.routing import router as charts_router

class ORJSONRenderer(BaseRenderer):
    media_type = 'application/json'

    def render(self, request, data, *, response_status):
        return orjson.dumps(data)


class ORJSONParser(Parser):
    def parse_body(self, request):
        return orjson.loads(request.body)


api = NinjaAPI(
    title='Bereve Systems API',
    version='1',
    auth=None,
    docs=Swagger(),
    renderer=ORJSONRenderer(),
    parser=ORJSONParser(),
)

api.add_router('/charts', charts_router)