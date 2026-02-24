from ninja import Router, Schema, Query, Field
from typing import List, Optional
from apps.bereve.utils.polars import compute_sma, compute_ema, compute_rsi, compute_stoch, compute_mfi, compute_keltner_channels, compute_bb, compute_vwap, compute_gaussian_channel
from apps.bereve.utils.output import print_msg
from ccxt.base.errors import ExchangeNotAvailable
import ccxt.async_support as ccxt
import polars as pl


router = Router()

EXCHANGE_PRIORITY = ['binance', 'toobit']


class ChartRequestSchema(Schema):
    """
    Parameters for requesting chart data along with computed technical indicators.
    """
    symbol: str = Field(
        ..., 
        description = 'The trading pair symbol (e.g., "BTC/USDT", "ETH/USDT")'
    )
    timeframe: str = Field(
        ..., 
        description = 'The candle timeframe (e.g., "1m", "1h", "1d")'
    )
    limit: int = Field(
        200, 
        description = 'The maximum number of candles to retrieve, default is 200'
    )
    sma: List[int] = Field(
        default = [], 
        description = 'Simple Moving Averages (SMA)'
    )
    ema: List[int] = Field(
        default = [], 
        description = 'Exponential Moving Averages (EMA)'
    )
    rsi: Optional[int] = Field(
        None, 
        description = 'Relative Strength Index (RSI)'
    )
    srsi: Optional[int] = Field(
        None, 
        description = 'Stochastic RSI (SRSI)'
    )
    mfi: Optional[int] = Field(
        None, 
        description = 'Money Flow Index (MFI)'
    )
    kc: Optional[int] = Field(
        None, 
        description = 'Keltner Channels (KC)'
    )
    bb: Optional[int] = Field(
        None, 
        description = 'Bollinger Bands (BB)'
    )
    vwap: bool = Field(
        False, 
        description = 'Volume Weighted Average Price (VWAP)'
    )
    gc: bool = Field(
        False, 
        description = 'Gaussian Channel (GC)'
    )


async def fetch_candles(cfg):
    symbol = cfg['symbol'].replace('_', '/')
    timeframe = cfg['timeframe'].lower()

    for ex_name in EXCHANGE_PRIORITY:
        exchange = getattr(ccxt, ex_name)({
            'enableRateLimit': True
        })

        async with exchange:
            try:
                if symbol not in await exchange.load_markets():
                    print_msg(f'{symbol} not found on exchange: {exchange}')
                    continue
            except ExchangeNotAvailable as exc:
                print_msg(f'Exchange not available: {exchange} ({exc})')
                await exchange.close()
                continue

            if not (ohlcv := await exchange.fetch_ohlcv(symbol, timeframe=timeframe, limit=cfg['limit'])):
                print_msg(f'Failed to fetch OHLCV from exchange: {exchange} ({symbol} / {timeframe})')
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
            upper, lower, ma = compute_keltner_channels(length)
            indicators += [
                upper.alias('kc_upper'),
                lower.alias('kc_lower'),
                ma.alias('kc_ma')
            ]

        if length := cfg['bb']:
            upper, lower, basis = compute_bb(length)
            indicators += [
                upper.alias('bb_upper'),
                lower.alias('bb_lower'),
                basis.alias('bb_basis')
            ]

        if cfg['vwap']:
            indicators.append(
                compute_vwap().alias('vwap')
            )

        if cfg['gc']:
            upper, lower, basis= compute_gaussian_channel()
            indicators += [
                upper.alias('gc_upper'),
                lower.alias('gc_lower'),
                basis.alias('gc_basis')
            ]

        return str(exchange), pl.DataFrame(
            ohlcv,
            schema = ['time', 'open', 'high', 'low', 'close', 'volume'],
            orient = 'row'
        ).with_columns(
            *indicators
        ).to_dicts()


@router.get('')
async def data(request, q: Query[ChartRequestSchema]):
    cfg = q.dict()
    exchange, candles = await fetch_candles(cfg)
    
    return {
        'candles': candles,
        'cfg': cfg | {'exchange': exchange}
    }