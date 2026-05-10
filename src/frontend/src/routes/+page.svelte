<script lang="ts">
    import { page } from '$app/stores';
    import { onMount } from 'svelte';
    import { createChart, CandlestickSeries, LineSeries, HistogramSeries, createTextWatermark, LineStyle } from 'lightweight-charts';
    import download from 'downloadjs';
    import type { ChartOptions, CandlestickData } from 'lightweight-charts';

    const base_url = ''
    let chartDiv

    let chartOptions = <ChartOptions> {
        autoSize: true,
        localization: {
            locale: 'en-US',
            timeFormatter: (time: number) => {
                const date = new Date(time * 1000);
                return date.toLocaleString('en-US', { month: 'short', day: 'numeric', year: 'numeric', hour: 'numeric', minute: 'numeric', hour12: true });
            }
        },
        layout: {
            textColor: '#dbdbdb',
            background: {
                type: 'solid',
                color: '#161616' 
            },
            panes: {
                separatorColor: 'gray',
                separatorHoverColor: 'brown',
                enableResize: true,
            },
            attributionLogo: true,
        },
        crosshair: {
            mode: 0,
            vertLine: {
                color: 'rgba(197, 203, 206, 0.5)',
                style: LineStyle.LargeDashed
            },
            horzLine: {
                color: 'rgba(197, 203, 206, 0.5)',
                style: LineStyle.LargeDashed
            },
        },
        grid: {
            vertLines: {
                visible: false
            },
            horzLines: {
                visible: false
            },
        },
        rightPriceScale: {
            autoScale: true,
            mode: 0,
            scaleMargins: {
                top: 0.05,
                bottom: 0.05,
            }
        },
        timeScale: {
            timeVisible: true,
            minBarSpacing: 0.01,
            rightOffset: 12,
            shiftVisibleRangeOnNewBar: true
        }
    }


    onMount(async () => {
        const url = `${base_url}/api/charts${$page.url.search}`
        const resp = await fetch(url)
        const data = await resp.json()
        console.log(data)

        const chart = createChart(chartDiv, chartOptions);

        const firstPane = chart.panes()[0];

        createTextWatermark(firstPane, {
            horzAlign: 'center',
            vertAlign: 'center',
            lines: [
                {
                    text: 'Bereve Trading',
                    color: '#787b860d',
                    fontSize: 100
                },
            ],
        });

        createTextWatermark(firstPane, {
            horzAlign: 'left',
            vertAlign: 'top',
            lines: [
                {
                    text: `${data.cfg.symbol} - ${data.cfg.timeframe} - ${data.cfg.exchange}`,
                    color: 'gray',
                    fontSize: 16,
                },
            ],
        });

        const candleSeries = chart.addSeries(CandlestickSeries, {
            priceFormat: {
                type: 'price',
                precision: 5,
                minMove: 0.00001,
            },
        }, 0);        
        const candleData = data.candles.map((candle) => (<CandlestickData> {
            time: candle.time,
            open: candle.open,
            high: candle.high,
            low: candle.low,
            close: candle.close,
        }));
        candleSeries.setData(candleData);

        const volumeSeries = chart.addSeries(HistogramSeries, {
            title: 'Vol',
            priceFormat: {
                type: 'volume',
            },
            priceScaleId: '',
            priceLineVisible: false,
            lastValueVisible: true,
        }, 0)
        volumeSeries.priceScale().applyOptions({
            scaleMargins: {
                top: 0.9,
                bottom: 0,
            },
        });
        const volumeData = data.candles.map((candle) => ({
            time: candle.time,
            value: candle.volume,
            color: candle.open < candle.close ? 'rgba(8, 153, 129, 0.20)' : 'rgba(242, 54, 69, 0.20)'
        }));
        volumeSeries.setData(volumeData);

        let paneCounter = 0

        for (const [indicator, value] of Object.entries(data.cfg)) {
            if (indicator == 'sma') {
                const smaLengths = value as number[];
                const minLength = Math.min(...smaLengths);
                const maxLength = Math.max(...smaLengths);

                smaLengths.forEach((v) => {
                    const ratio = maxLength === minLength ? 0 : (v - minLength) / (maxLength - minLength);
                    const greenChannel = Math.round(255 * (1 - ratio));
                    const dynamicColor = `rgb(255, ${greenChannel}, 0)`;

                    const smaData = data.candles.map((candle) => ({
                        time: candle.time,
                        value: candle[`sma_${v}`] ?? candle.close,
                        color: candle[`sma_${v}`] === null ? 'transparent' : dynamicColor,
                    }));
                    
                    const smaSeries = chart.addSeries(LineSeries, {
                        title: `SMA ${v}`,
                        color: dynamicColor,
                        lineWidth: 1,
                        priceLineVisible: false,
                        lastValueVisible: true,
                    }, 0);
                    smaSeries.setData(smaData);
                });
            }

            if (indicator == 'ema') {
                const emaLengths = value as number[];
                const minLength = Math.min(...emaLengths);
                const maxLength = Math.max(...emaLengths);

                emaLengths.forEach((v) => {
                    const ratio = maxLength === minLength ? 0 : (v - minLength) / (maxLength - minLength);
                    const rChannel = Math.round(255 * (1 - ratio));
                    const gChannel = Math.round(100 + 155 * (1 - ratio));
                    const bChannel = Math.round(255 * (1 - ratio));
                    const dynamicColor = `rgb(${rChannel}, ${gChannel}, ${bChannel})`;

                    const emaData = data.candles.map((candle) => ({
                        time: candle.time,
                        value: candle[`ema_${v}`] ?? candle.close,
                        color: candle[`ema_${v}`] === null ? 'transparent' : dynamicColor,
                    }));
                    
                    const emaSeries = chart.addSeries(LineSeries, {
                        title: `EMA ${v}`,
                        color: dynamicColor, 
                        lineWidth: 1,
                        priceLineVisible: false,
                        lastValueVisible: true,
                    }, 0);
                    
                    emaSeries.setData(emaData);
                });
            }

            if (indicator == 'vwap' && value === true) {
                    const vwapData = data.candles.map((candle) => ({
                        time: candle.time,
                        value: candle.vwap
                    }));
                    
                    const vwapSeries = chart.addSeries(LineSeries, {
                        title: 'VWAP',
                        color: 'blue', 
                        lineWidth: 1,
                        priceLineVisible: false,
                        lastValueVisible: true,
                    }, 0);
                    
                    vwapSeries.setData(vwapData);
            }

            if (indicator == 'rsi' && value !== null) {
                paneCounter += 1

                const rsiData = data.candles.map((candle) => ({
                    time: candle.time,
                    value: candle.rsi ?? 50,
                    color: [null, 100].includes(candle.rsi) ? 'transparent' : '#7E57C2',
                }));

                const rsiSeries = chart.addSeries(LineSeries, {
                    title: `RSI ${value}`,
                    lineWidth: 1,
                    priceLineVisible: false,
                    lastValueVisible: true,
                }, paneCounter);
                rsiSeries.setData(rsiData);

                const rsiMidSeries = chart.addSeries(LineSeries, {
                    title: '',
                    color: '#787B86',
                    lineWidth: 1,
                    lineStyle: LineStyle.LargeDashed,
                    priceLineVisible: false,
                    lastValueVisible: false,
                }, paneCounter);
                const rsiMidData = data.candles.map((candle) => ({
                    time: candle.time,
                    value: 50,
                })); 
                rsiMidSeries.setData(rsiMidData);

                const rsiObSeries = chart.addSeries(LineSeries, {
                    title: '',
                    lineWidth: 1,
                    lineStyle: LineStyle.LargeDashed,
                    priceLineVisible: false,
                    lastValueVisible: false,
                }, paneCounter);
                const rsiObData = data.candles.map((candle) => ({
                    time: candle.time,
                    value: 80,
                    color: candle.rsi >= 80 ? 'green' : '#787B86',
                })); 
                rsiObSeries.setData(rsiObData);

                const rsiOsSeries = chart.addSeries(LineSeries, {
                    title: '',
                    lineWidth: 1,
                    lineStyle: LineStyle.LargeDashed,
                    priceLineVisible: false,
                    lastValueVisible: false,
                }, paneCounter);
                const rsiOsData = data.candles.map((candle) => ({
                    time: candle.time,
                    value: 20,
                    color: candle.rsi <= 20 ? 'red' : '#787B86',
                })); 
                rsiOsSeries.setData(rsiOsData);
            }

            if (indicator == 'srsi' && value !== null) {
                paneCounter += 1

                const srsiKData = data.candles.map((candle) => ({
                    time: candle.time,
                    value: candle.srsi_k ?? 50,
                }));

                const srsiKSeries = chart.addSeries(LineSeries, {
                    title: 'SRSI K',
                    color: '#2962FF',
                    lineWidth: 1,
                    priceLineVisible: false,
                    lastValueVisible: true,
                }, paneCounter);
                srsiKSeries.setData(srsiKData);

                const srsiDData = data.candles.map((candle) => ({
                    time: candle.time,
                    value: candle.srsi_d ?? 50,
                }));

                const srsiDSeries = chart.addSeries(LineSeries, {
                    title: 'SRSI D',
                    color: '#FF6D00',
                    lineWidth: 1,
                    priceLineVisible: false,
                    lastValueVisible: true,
                }, paneCounter);
                srsiDSeries.setData(srsiDData);

                const srsiMidSeries = chart.addSeries(LineSeries, {
                    title: '',
                    color: '#787B86',
                    lineWidth: 1,
                    lineStyle: LineStyle.LargeDashed,
                    priceLineVisible: false,
                    lastValueVisible: false,
                }, paneCounter);
                const srsiMidData = data.candles.map((candle) => ({
                    time: candle.time,
                    value: 50
                })); 
                srsiMidSeries.setData(srsiMidData);

                const srsiObSeries = chart.addSeries(LineSeries, {
                    title: '',
                    lineWidth: 1,
                    lineStyle: LineStyle.LargeDashed,
                    priceLineVisible: false,
                    lastValueVisible: false,
                }, paneCounter);
                const srsiObData = data.candles.map((candle) => ({
                    time: candle.time,
                    value: 80,
                    color: candle.srsi_d >= 80 ? 'green' : '#787B86',
                })); 
                srsiObSeries.setData(srsiObData);

                const srsiOsSeries = chart.addSeries(LineSeries, {
                    title: '',
                    lineWidth: 1,
                    lineStyle: LineStyle.LargeDashed,
                    priceLineVisible: false,
                    lastValueVisible: false,
                }, paneCounter);
                const srsiOsData = data.candles.map((candle) => ({
                    time: candle.time,
                    value: 20,
                    color: candle.srsi_d <= 20 ? 'red' : '#787B86',
                })); 
                srsiOsSeries.setData(srsiOsData);
            }

            if (indicator == 'mfi' && value !== null) {
                paneCounter += 1

                const mfiData = data.candles.map((candle) => ({
                    time: candle.time,
                    value: candle.mfi ?? 50,
                }));

                const mfiSeries = chart.addSeries(LineSeries, {
                    title: `MFI ${value}`,
                    color: '#7E57C2',
                    lineWidth: 1,
                    priceLineVisible: false,
                    lastValueVisible: true,
                }, paneCounter);
                mfiSeries.setData(mfiData);

                const mfiMidSeries = chart.addSeries(LineSeries, {
                    title: '',
                    color: '#787B86',
                    lineWidth: 1,
                    lineStyle: LineStyle.LargeDashed,
                    priceLineVisible: false,
                    lastValueVisible: false,
                }, paneCounter);
                const mfiMidData = data.candles.map((candle) => ({
                    time: candle.time,
                    value: 50,
                })); 
                mfiMidSeries.setData(mfiMidData);

                const mfiObSeries = chart.addSeries(LineSeries, {
                    title: '',
                    lineWidth: 1,
                    lineStyle: LineStyle.LargeDashed,
                    priceLineVisible: false,
                    lastValueVisible: false,
                }, paneCounter);
                const mfiObData = data.candles.map((candle) => ({
                    time: candle.time,
                    value: 80,
                    color: candle.mfi >= 80 ? 'green' : '#787B86',
                })); 
                mfiObSeries.setData(mfiObData);

                const mfiOsSeries = chart.addSeries(LineSeries, {
                    title: '',
                    lineWidth: 1,
                    lineStyle: LineStyle.LargeDashed,
                    priceLineVisible: false,
                    lastValueVisible: false,
                }, paneCounter);
                const mfiOsData = data.candles.map((candle) => ({
                    time: candle.time,
                    value: 20,
                    color: candle.mfi <= 20 ? 'red' : '#787B86',
                })); 
                mfiOsSeries.setData(mfiOsData);
            }

            if (indicator == 'kc' && value !== null) {
                const kcMaData = data.candles.map((candle) => ({
                    time: candle.time,
                    value: candle.kc_ma ?? candle.close,
                    color: candle.kc_ma === null ? 'transparent' : 'white'
                }));

                const kcMaSeries = chart.addSeries(LineSeries, {
                    title: 'KC MA',
                    lineWidth: 1,
                    priceLineVisible: false,
                    lastValueVisible: true,
                }, 0);
                kcMaSeries.setData(kcMaData);

                const kcUpperData = data.candles.map((candle) => ({
                    time: candle.time,
                    value: candle.kc_upper ?? candle.close,
                    color: candle.kc_upper === null ? 'transparent' : 'red'
                }));

                const kcUpperSeries = chart.addSeries(LineSeries, {
                    title: 'KC Upper',
                    color: '#F23645',
                    lineWidth: 1,
                    priceLineVisible: false,
                    lastValueVisible: true,
                }, 0);
                kcUpperSeries.setData(kcUpperData);

                const kcLowerData = data.candles.map((candle) => ({
                    time: candle.time,
                    value: candle.kc_lower ?? candle.close,
                    color: candle.kc_lower === null ? 'transparent' : 'green'
                }));

                const kcLowerSeries = chart.addSeries(LineSeries, {
                    title: 'KC Lower',
                    color: '#089981',
                    lineWidth: 1,
                    priceLineVisible: false,
                    lastValueVisible: true,
                }, 0);
                kcLowerSeries.setData(kcLowerData);
            }

            if (indicator == 'bb' && value !== null) {
                const bbBasisData = data.candles.map((candle) => ({
                    time: candle.time,
                    value: candle.bb_basis ?? candle.close,
                    color: candle.bb_basis === null ? 'transparent' : 'white'
                }));

                const bbBasisSeries = chart.addSeries(LineSeries, {
                    title: `BB ${value}`,
                    lineWidth: 1,
                    priceLineVisible: false,
                    lastValueVisible: true,
                }, 0);
                bbBasisSeries.setData(bbBasisData);

                const bbUpperData = data.candles.map((candle) => ({
                    time: candle.time,
                    value: candle.bb_upper ?? candle.close,
                    color: candle.bb_upper === null ? 'transparent' : 'red'
                }));

                const bbUpperSeries = chart.addSeries(LineSeries, {
                    title: 'BB Upper',
                    color: '#F23645',
                    lineWidth: 1,
                    priceLineVisible: false,
                    lastValueVisible: true,
                }, 0);
                bbUpperSeries.setData(bbUpperData);

                const bbLowerData = data.candles.map((candle) => ({
                    time: candle.time,
                    value: candle.bb_lower ?? candle.close,
                    color: candle.bb_lower === null ? 'transparent' : 'green'
                }));

                const bbLowerSeries = chart.addSeries(LineSeries, {
                    title: 'BB Lower',
                    color: '#089981',
                    lineWidth: 1,
                    priceLineVisible: false,
                    lastValueVisible: true,
                }, 0);
                bbLowerSeries.setData(bbLowerData);
            }

            if (indicator == 'gc' && value === true) {
                const gcBasisData = data.candles.map((candle) => ({
                    time: candle.time,
                    value: candle.gc_basis ?? candle.close,
                    color: candle.gc_basis === null ? 'transparent' : 'cyan'
                }));

                const gcBasisSeries = chart.addSeries(LineSeries, {
                    title: 'GC Basis',
                    lineWidth: 2,
                    priceLineVisible: false,
                    lastValueVisible: true,
                }, 0);
                gcBasisSeries.setData(gcBasisData);

                const gcUpperData = data.candles.map((candle) => ({
                    time: candle.time,
                    value: candle.gc_upper ?? candle.close,
                    color: candle.gc_upper === null ? 'transparent' : 'cyan'
                }));

                const gcUpperSeries = chart.addSeries(LineSeries, {
                    title: 'GC Upper',
                    color: '#F23645',
                    lineWidth: 1,
                    lineStyle: LineStyle.LargeDashed,
                    priceLineVisible: false,
                    lastValueVisible: true,
                }, 0);
                gcUpperSeries.setData(gcUpperData);

                const gcLowerData = data.candles.map((candle) => ({
                    time: candle.time,
                    value: candle.gc_lower ?? candle.close,
                    color: candle.gc_lower === null ? 'transparent' : 'cyan'
                }));

                const gcLowerSeries = chart.addSeries(LineSeries, {
                    title: 'GC Lower',
                    color: '#089981',
                    lineWidth: 1,
                    lineStyle: LineStyle.LargeDashed,
                    priceLineVisible: false,
                    lastValueVisible: true,
                }, 0);
                gcLowerSeries.setData(gcLowerData);
            }

        }
        for (let i = paneCounter; i >= 1; i--) {
            chart.panes()[i].setStretchFactor(0.5);
        }
        
        chart.timeScale().fitContent();
        
        if ($page.url.searchParams.get('download') == 'true') {
            chart.takeScreenshot().toBlob(download)
        }
    })

</script>

<div class="chart" bind:this={chartDiv}></div>

<style>
    div.chart {
        width: 100%;
        height: 100%;
    }
</style>