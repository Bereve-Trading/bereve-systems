import polars as pl
from math import sqrt, cos, pi


def compute_ema(length: int, source=pl.col('close')):
    return source.ewm_mean(span=length, min_periods=length, adjust=False)


def compute_sma(length: int, source=pl.col('close')):
    return source.rolling_mean(window_size=length, min_samples=length)


def compute_tr():
    return pl.max_horizontal(
        pl.col('high') - pl.col('low'),
        (pl.col('high') - pl.col('close').shift(1)).abs(),
        (pl.col('low') - pl.col('close').shift(1)).abs()
    )


def compute_atr(atr_length):
    tr = compute_tr()
    return tr.ewm_mean(alpha=1 / atr_length, adjust=False)


def compute_vwap(source=pl.col('close')):
    volume = pl.col('volume')
    return (source * volume).cum_sum() / volume.cum_sum()


def compute_vwma(length: int, source=pl.col('close')):
    volume = pl.col('volume')
    sma_pv = compute_sma(length, source=(source * volume))
    sma_vol = compute_sma(length, source=volume)
    return pl.when(sma_vol == 0).then(compute_sma(length, source=source)).otherwise(sma_pv / sma_vol)


def compute_dmi(smoothing_length: int):
    tr = compute_tr()
    tr_smooth = tr.ewm_mean(alpha=1 / smoothing_length, adjust=False)
    up_move = pl.col('high') - pl.col('high').shift(1)
    down_move = pl.col('low').shift(1) - pl.col('low')
    plus_dm = pl.when((up_move > down_move) & (up_move > 0)).then(up_move).otherwise(0)
    minus_dm = pl.when((down_move > up_move) & (down_move > 0)).then(down_move).otherwise(0)
    plus_dm_smooth = plus_dm.ewm_mean(alpha=1 / smoothing_length, adjust=False)
    minus_dm_smooth = minus_dm.ewm_mean(alpha=1 / smoothing_length, adjust=False)
    plus_di = (plus_dm_smooth / tr_smooth) * 100
    minus_di = (minus_dm_smooth / tr_smooth) * 100
    return plus_di, minus_di


def compute_adx(adx_length: int, smoothing_length: int):
    plus_di, minus_di = compute_dmi(smoothing_length)
    di_sum = plus_di + minus_di
    di_diff = (plus_di - minus_di).abs()
    dx = pl.when(di_sum == 0).then(0).otherwise((di_diff / di_sum) * 100)
    adx = dx.ewm_mean(alpha=1 / adx_length, adjust=False)
    return adx


def compute_macd(fast_length=12, slow_length=26, signal_length=9, source=pl.col('close')):
    fast_ema = source.ewm_mean(span=fast_length, adjust=False)
    slow_ema = source.ewm_mean(span=slow_length, adjust=False)
    macd_line = fast_ema - slow_ema
    signal_line = macd_line.ewm_mean(span=signal_length, adjust=False)
    histogram = macd_line - signal_line
    return [
        macd_line.alias('macd'),
        signal_line.alias('macd_signal'),
        histogram.alias('macd_hist')
    ]


def compute_rsi(rsi_length: int):
    delta = pl.col('close').diff()
    gain = pl.when(delta > 0).then(delta).otherwise(0)
    loss = pl.when(delta < 0).then(-delta).otherwise(0)
    avg_gain = gain.ewm_mean(alpha=1 / rsi_length, adjust=False)
    avg_loss = loss.ewm_mean(alpha=1 / rsi_length, adjust=False)
    rs_sum = avg_gain + avg_loss
    rsi = pl.when(rs_sum == 0).then(100).otherwise(100 * avg_gain / rs_sum)
    return rsi


def compute_stoch(source, high, low, length: int, smooth_k: int = 3, smooth_d: int = 3):
    max_high = high.rolling_max(length)
    min_low = low.rolling_min(length)
    range_diff = max_high - min_low
    stoch = pl.when(range_diff == 0).then(0).otherwise((source - min_low) / range_diff * 100)
    k = stoch if smooth_k <= 1 else stoch.rolling_mean(window_size=smooth_k)
    d = k if smooth_d <= 1 else k.rolling_mean(window_size=smooth_d)
    return stoch, k, d


def compute_stoch_rsi(rsi_length=14, stoch_length=14, smooth_k=3, smooth_d=3):
    rsi = compute_rsi(rsi_length)
    stoch, k, d = compute_stoch(rsi, rsi, rsi, stoch_length, smooth_k, smooth_d)
    return stoch, k, d


def compute_mfi(mfi_length):
    src = (pl.col('high') + pl.col('low') + pl.col('close')) / 3
    delta = src.diff()
    pmf = pl.when(delta > 0).then(src * pl.col('volume')).otherwise(0)
    nmf = pl.when(delta < 0).then(src * pl.col('volume')).otherwise(0)
    upper = pmf.rolling_sum(window_size=mfi_length)
    lower = nmf.rolling_sum(window_size=mfi_length)
    return pl.when(lower == 0).then(100).otherwise(100 - (100 / (1 + upper / lower)))


def compute_bb(length=20, mult=2.0, source=pl.col('close')):
    basis = source.rolling_mean(window_size=length)
    stdev = source.rolling_std(window_size=length, ddof=0)
    dev = mult * stdev
    upper = basis + dev
    lower = basis - dev
    return [
        upper.alias('bb_upper'),
        lower.alias('bb_lower'),
        basis.alias('bb_basis')
    ]


def compute_keltner_channels(kc_length=20, atr_length=10, mult=2):
    ma = compute_ema(kc_length)
    atr = compute_atr(atr_length)
    upper = ma + (atr * mult)
    lower = ma - (atr * mult)
    return upper, lower, ma


def compute_gaussian_channel(
    length: int = 144, 
    poles: int = 4, 
    mult: float = 1.414, 
    mode_lag: bool = False, 
    mode_fast: bool = False, 
    source: pl.Expr = None
):
    if source is None:
        source = (pl.col('high') + pl.col('low') + pl.col('close')) / 3
   
    hl = pl.col('high') - pl.col('low')
    h_pc = (pl.col('high') - pl.col('close').shift(1)).abs()
    l_pc = (pl.col('low') - pl.col('close').shift(1)).abs()
    tr = pl.max_horizontal(hl, h_pc, l_pc).fill_null(hl)

    pi2 = 2 * pi
    beta = (1 - cos(pi2 / length)) / (pow(1.414, 2 / poles) - 1)
    alpha = -beta + sqrt(beta**2 + 2 * beta)

    if mode_lag:
        lag = round((length - 1) / (2 * poles))
        srcdata = source + source - source.shift(lag)
        trdata = tr + tr - tr.shift(lag)
    else:
        srcdata = source
        trdata = tr

    filt1 = srcdata.ewm_mean(alpha=alpha, adjust=False)
    filtn = filt1
    for _ in range(1, poles):
        filtn = filtn.ewm_mean(alpha=alpha, adjust=False)

    filt1_tr = trdata.ewm_mean(alpha=alpha, adjust=False)
    filtn_tr = filt1_tr
    for _ in range(1, poles):
        filtn_tr = filtn_tr.ewm_mean(alpha=alpha, adjust=False)

    if mode_fast:
        filt = (filtn + filt1) / 2
        filt_tr = (filtn_tr + filt1_tr) / 2
    else:
        filt = filtn
        filt_tr = filtn_tr

    upper = filt + (filt_tr * mult)
    lower = filt - (filt_tr * mult)

    return [
        upper.alias('gc_upper'),
        lower.alias('gc_lower'),
        filt.alias('gc_basis')
    ]