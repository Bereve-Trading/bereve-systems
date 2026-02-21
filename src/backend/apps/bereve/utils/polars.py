import polars as pl


def compute_ema(length, source=pl.col('close')):
    return source.ewm_mean(span=length, min_samples=length, adjust=False).fill_null(source)


def compute_sma(length, source=pl.col('close')):
    return source.rolling_mean(window_size=length, min_samples=length).fill_null(source)


def compute_tr():
    return pl.max_horizontal(
        pl.col('high') - pl.col('low'),
        (pl.col('high') - pl.col('close').shift(1)).abs(),
        (pl.col('low') - pl.col('close').shift(1)).abs()
    )


def compute_atr(atr_length):
    tr = compute_tr()
    return tr.ewm_mean(alpha=1 / atr_length)


def compute_vwap(source=pl.col('close')):
    volume = pl.col('volume')
    return (source * volume).cum_sum() / volume.cum_sum()


def compute_vwma(length, source=pl.col('close')):
    volume = pl.col('volume')
    return compute_sma(length, source=(source * volume)) / compute_sma(length, source=volume)


def compute_dmi(smoothing_length):
    tr = compute_tr()
    tr_smooth = tr.ewm_mean(alpha=1 / smoothing_length)
    high = pl.col('high').diff().abs()
    low = pl.col('low').diff().abs()
    plus_dm = pl.when(high > low).then(high).otherwise(0)
    minus_dm = pl.when(low > high).then(low).otherwise(0)
    plus_di = (plus_dm.ewm_mean(alpha=1 / smoothing_length) / tr_smooth) * 100
    minus_di = (minus_dm.ewm_mean(alpha=1 / smoothing_length) / tr_smooth) * 100
    return [
        plus_di,
        minus_di
    ]


def compute_adx(adx_length, smoothing_length):
    plus_di, minus_di = compute_dmi(smoothing_length)
    dx = ((plus_di - minus_di).abs() / (plus_di + minus_di)) * 100
    return dx.ewm_mean(alpha=1 / adx_length, adjust=False)


def compute_rsi(rsi_length):
    delta = pl.col('close').diff()
    gain = pl.when(delta > 0).then(delta).otherwise(0)
    loss = pl.when(delta < 0).then(-delta).otherwise(0)
    avg_gain = gain.ewm_mean(alpha=1 / rsi_length, adjust=False)
    avg_loss = loss.ewm_mean(alpha=1 / rsi_length, adjust=False)
    rs = pl.when(avg_loss == 0).then(float('inf')).otherwise(avg_gain / avg_loss)
    return 100 - (100 / (1 + rs))


def compute_mfi(mfi_length):
    src = (pl.col('high') + pl.col('low') + pl.col('close')) / 3
    delta = src.diff()
    pmf = pl.when(delta > 0).then(src * pl.col('volume')).otherwise(0)
    nmf = pl.when(delta < 0).then(src * pl.col('volume')).otherwise(0)
    upper = pmf.rolling_sum(window_size=mfi_length)
    lower = nmf.rolling_sum(window_size=mfi_length)
    return pl.when(lower == 0).then(100).otherwise(100 - (100 / (1 + upper / lower)))


def compute_stoch(source, high, low, length, smooth_k=0, smooth_d=0):
    max_high = high.rolling_max(length)
    min_low = low.rolling_min(length)
    stoch = (source - min_low) / (max_high - min_low) * 100
    k = stoch.rolling_mean(window_size=smooth_k, min_samples=smooth_k).fill_null(0)
    d = k.rolling_mean(window_size=smooth_d, min_samples=smooth_d).fill_null(0)
    return stoch, k, d


def compute_stoch_rsi(rsi_length=14, stoch_length=14, smooth_k=3, smooth_d=3):
    rsi = compute_rsi(rsi_length)
    stoch_rsi = compute_stoch(rsi, rsi, rsi, stoch_length, smooth_k, smooth_d)
    return rsi, *stoch_rsi


def compute_keltner_channels(kc_length=20, atr_length=10, mult=2):
    ma = compute_ema(kc_length)
    atr = compute_atr(atr_length)
    upper = ma + atr * mult
    lower = ma - atr * mult
    return upper, lower, ma, atr