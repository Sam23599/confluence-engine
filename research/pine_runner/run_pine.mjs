// Run a Pine Script file on local candles, outside TradingView, and write what it did as JSON.
//
//   node run_pine.mjs <script.pine> <candles.csv> <minutes per candle> <last N candles> <out.json> [options]
//
// Options (all optional, placed after the five arguments):
//   --set "<input title>=<value>"   change an input, as in the script's settings window (can be repeated)
//   --add <file.pine>               run these extra Pine lines after the script (to plot inner values; can be repeated)
//   --deep                          build higher timeframes from the whole candle file. Without it the runtime only
//                                   loads them from about 30 days before the first candle
//   --no-plots                      leave the plots out of the output (much smaller file)
//
// The candle file has the columns time (ms, UTC), open, high, low, close, volume. Higher timeframes that the script
// asks for are built from the same candles on the UTC grid. Output: strategy trades (if any), alerts and plots.
// closedTrades holds one row per closed part of a position (a position closed at TP1 and TP2 gives two rows).
// Set MINTICK=0.0001 (for example) for coins whose price step is not 0.01, and MINCONTRACT=0.001 (or 1) to see what the smallest order size does.
// Needs the PineTS runtime:  npm install   (in this folder; used for testing only, not part of the script)
import fs from 'node:fs';
import { createRequire } from 'node:module';
const require = createRequire(import.meta.url);
const { PineTS, BaseProvider, Indicator, aggregateCandles } = require('pinets');

const [scriptPath, csvPath, minutes, lastN, outPath, ...options] = process.argv.slice(2);
const inputs = [], extraFiles = [];
let deep = false, keepPlots = true;
while (options.length) {
    const flag = options.shift();
    if (flag === '--set') inputs.push(options.shift());
    else if (flag === '--add') extraFiles.push(options.shift());
    else if (flag === '--deep') deep = true;
    else if (flag === '--no-plots') keepPlots = false;
    else throw new Error('unknown option ' + flag);
}

const TF = String(minutes) === '1440' ? 'D' : String(minutes);
const stepMs = Number(minutes) * 60000;
const rows = fs.readFileSync(csvPath, 'utf8').trim().split('\n').slice(1).map((r) => r.split(',').map(Number));
const all = rows.map((r) => ({ openTime: r[0], open: r[1], high: r[2], low: r[3], close: r[4], volume: r[5], closeTime: r[0] + stepMs }));
const symbol = csvPath.split('/').pop().split('_')[0];

class LocalProvider extends BaseProvider {
    constructor() { super({ requiresApiKey: false, providerName: 'Local' }); this.configure({}); this.calls = []; }
    getSupportedTimeframes() { return new Set([TF]); }
    aggregatesOnCalendarGrid() { return true; }
    async getMarketData(ticker, tf, limit, sDate, eDate) {
        this.calls.push([ticker, tf, limit, sDate, eDate]);
        let out = tf === TF ? all : aggregateCandles(all, tf, TF, { calendarGrid: true });
        if (sDate !== undefined && !(deep && tf !== TF)) out = out.filter((k) => k.openTime >= sDate);
        if (eDate !== undefined) out = out.filter((k) => k.openTime <= eDate);
        if (limit && sDate === undefined) out = out.slice(-limit);
        return out.map((k) => ({ ...k }));
    }
    async _getMarketDataNative(...a) { return this.getMarketData(...a); }
    async getSymbolInfo() {
        const tick = Number(process.env.MINTICK || 0.01);
        return { ticker: symbol, tickerid: 'BINANCE:' + symbol, root: symbol, prefix: 'BINANCE', description: symbol, type: 'crypto',
                 currency: 'USDT', basecurrency: symbol.replace('USDT', ''), timezone: 'Etc/UTC', session: '24x7', mintick: tick,
                 minmove: 1, pricescale: Math.round(1 / tick), pointvalue: 1, volumetype: 'base', mincontract: Number(process.env.MINCONTRACT || 0.000001) };
    }
}

const script = new Indicator([scriptPath, ...extraFiles].map((f) => fs.readFileSync(f, 'utf8')).join('\n'));
for (const text of inputs) {
    const at = text.lastIndexOf('=');
    const raw = text.slice(at + 1);
    script.input[text.slice(0, at)] = raw === 'true' ? true : raw === 'false' ? false : Number.isNaN(Number(raw)) ? raw : Number(raw);
}
const provider = new LocalProvider();
const pine = new PineTS(provider, symbol, TF, Number(lastN) || all.length);
pine.setAlertMode('all');
pine.setMaxLoops(1e9);
const t0 = Date.now();
const ctx = await pine.run(script);
const secs = (Date.now() - t0) / 1000;
const pick = (v) => (v && typeof v === 'object' && 'value' in v ? v.value : v);
const plots = {};
if (keepPlots) for (const [k, p] of Object.entries(ctx.plots || {})) if (Array.isArray(p?.data)) plots[k] = p.data.map((d) => [d.time, pick(d)]);
const out = { secs, keys: Object.keys(ctx), alerts: ctx.alerts ?? null, warnings: ctx.warnings ?? [], plots };
const st = ctx.strategy ?? ctx.pine?.strategy;
if (st) Object.assign(out, { strategyKeys: Object.keys(st), closedTrades: st.closedtrades, openTrades: st.opentrades, netProfit: st.netprofit });
fs.writeFileSync(outPath, JSON.stringify(out, (k, v) => (typeof v === 'bigint' ? String(v) : v)));
console.log(`ran in ${secs.toFixed(1)}s; context keys: ${out.keys.join(', ')}`);
console.log('strategy keys:', out.strategyKeys?.join(', '));
console.log('plots:', Object.keys(plots).join(' | '));
console.log('alerts:', Array.isArray(out.alerts) ? out.alerts.length : out.alerts, ' htf calls:', JSON.stringify(provider.calls.slice(0, 8)));
