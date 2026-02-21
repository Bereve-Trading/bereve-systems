from ninja import Router, Schema, Query
from typing import List
from apps.bereve.utils.polars import compute_sma, compute_ema, compute_rsi, compute_stoch, compute_mfi, compute_keltner_channels, compute_vwap
import ccxt.async_support as ccxt
import polars as pl


router = Router()

EXCHANGE_PRIORITY = ['toobit']


class ChartRequestSchema(Schema):
    symbol: str
    timeframe: str
    limit: int = 200
    sma: List[int] = []
    ema: List[int] = []
    rsi: int = None
    srsi: int = None
    mfi: int = None
    kc: int = None
    vwap: bool = False


async def fetch_candles(cfg):
    symbol = cfg['symbol'].replace('_', '/')
    timeframe = cfg['timeframe'].lower()
    last_error = None

    for ex_name in EXCHANGE_PRIORITY:
        try:
            exchange = getattr(ccxt, ex_name)({
                'enableRateLimit': True
            })

            async with exchange:
                if symbol not in await exchange.load_markets():
                    continue

                if not (ohlcv := await exchange.fetch_ohlcv(symbol, timeframe=timeframe, limit=cfg['limit'])):
                    continue

            indicators = []

            for length in cfg['sma']:
                indicators.append(
                    compute_sma(length).alias(f'sma_{length}')
                )

            for length in cfg['ema']:
                indicators.append(
                    compute_ema(length).alias(f'ema_{length}')
                )

            if length := cfg['rsi']:
                indicators.append(
                    compute_rsi(length).alias('rsi')
                )

            if length := cfg['srsi']:
                rsi = compute_rsi(length)
                stoch, k, d = compute_stoch(rsi, rsi, rsi, length, 3, 3)
                indicators += [
                    k.alias('srsi_k'),
                    d.alias('srsi_d')
                ]

            if length := cfg['mfi']:
                indicators.append(
                    compute_mfi(length).alias('mfi')
                )

            if length := cfg['kc']:
                upper, lower, ma, atr = compute_keltner_channels(length)
                indicators += [
                    upper.alias('kc_upper'),
                    lower.alias('kc_lower'),
                    ma.alias('kc_ma')
                ]

            if cfg['vwap']:
                indicators.append(
                    compute_vwap().alias('vwap')
                )

            return pl.DataFrame(
                ohlcv,
                schema = ['time', 'open', 'high', 'low', 'close', 'volume'],
                orient = 'row'
            ).with_columns(
                *indicators
            ).to_dicts()

        except Exception as exc:
            last_error = str(exc)
            continue

    raise RuntimeError(f'Failed to fetch: {symbol} ({timeframe}). Error: {last_error}')


@router.get('')
async def data(request, q: Query[ChartRequestSchema]):
    cfg = q.dict()
    candles = await fetch_candles(cfg)
    
    return {
        'candles': candles,
        'cfg': cfg
    }