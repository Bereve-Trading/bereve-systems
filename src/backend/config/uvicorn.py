import sys
import builtins

import uvicorn
import rich
import rich.pretty
import rich.traceback

builtins.print = rich.print
rich.pretty.install()
rich.traceback.install()


def create_app():
    from django_asgi_lifespan.asgi import get_asgi_application
    return get_asgi_application()


def main():
    uvicorn.run(
        app='config.uvicorn:create_app',
        host='0.0.0.0',  # noqa: S104
        port=8000,
        workers=1,
        interface='asgi3',
        loop='uvloop',
        http='httptools',
        ws='auto',
        lifespan='on',
        forwarded_allow_ips='*',
        proxy_headers=True,
        server_header=False,
        date_header=False,
        access_log=True,
        reload=True,
        root_path=sys.argv[1] if len(sys.argv) >= 2 else '',
        factory=True,
    )


if __name__ == '__main__':
    main()
