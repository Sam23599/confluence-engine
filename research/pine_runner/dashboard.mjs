// Run a whole script, watchlist included, on local candles of several coins and write its dashboard table and alerts as JSON.
//
//   node dashboard.mjs <script.pine> <folder> <chart coin> <minutes per candle> <last N candles> <out.json> ["input title=value" ...]
//
// The folder holds COINUSDT.csv (chart candles; higher timeframes are built from them) or COINUSDT_60.csv, COINUSDT_240.csv, COINUSDT_D.csv ... as well.
// Used for the dashboard pictures in the guide (make_charts.py), to see that every row fills, and by live_pine.py. run_pine.mjs compares trades.
import fs from 'node:fs';
import { createRequire } from 'node:module';
const { PineTS, BaseProvider, Indicator, aggregateCandles } = createRequire(import.meta.url)('pinets');

const [scriptPath, dir, coin, minutes, lastN, outPath, ...sets] = process.argv.slice(2);
const TF = String(minutes), stepMs = Number(minutes) * 60000, files = {}, higher = {};
const plain = (t) => String(t).split(':').pop().replace('.P', '');                      // BINANCE:BTCUSDT.P -> BTCUSDT
const read = (file, ms) => (files[file] ??= fs.readFileSync(`${dir}/${file}.csv`, 'utf8').trim().split('\n').slice(1).map((x) => x.split(',').map(Number))
    .map((r) => ({ openTime: r[0], open: r[1], high: r[2], low: r[3], close: r[4], volume: r[5], closeTime: r[0] + ms })));
const load = (s) => read(s, stepMs);
const MS = { 60: 3600000, 240: 14400000, D: 86400000, '1D': 86400000 };
const highTf = (s, tf) => (fs.existsSync(`${dir}/${s}_${tf.replace('1D', 'D')}.csv`) ? read(`${s}_${tf.replace('1D', 'D')}`, MS[tf]) : aggregateCandles(load(s), tf, TF, { calendarGrid: true }));

class LocalProvider extends BaseProvider {
    constructor() { super({ requiresApiKey: false, providerName: 'Local' }); this.configure({}); }
    getSupportedTimeframes() { return new Set([TF]); }
    aggregatesOnCalendarGrid() { return true; }
    async getMarketData(ticker, tf, limit, sDate, eDate) {
        const s = plain(ticker);
        let out = tf === TF ? load(s) : (higher[s + tf] ??= highTf(s, tf));
        if (sDate !== undefined && tf === TF) out = out.filter((k) => k.openTime >= sDate);      // higher timeframes keep their whole history
        if (eDate !== undefined) out = out.filter((k) => k.openTime <= eDate);
        if (limit && sDate === undefined) out = out.slice(-limit);
        return out.map((k) => ({ ...k }));
    }
    async _getMarketDataNative(...a) { return this.getMarketData(...a); }
    async getSymbolInfo(t) {
        const s = plain(t), full = String(t).split(':').pop(), tick = load(s).at(-1).close > 10 ? 0.01 : load(s).at(-1).close > 0.5 ? 0.0001 : 0.00001;
        return { ticker: full, tickerid: 'BINANCE:' + full, root: s, prefix: 'BINANCE', description: s, type: 'crypto', currency: 'USDT', basecurrency: s.replace('USDT', ''),
                 timezone: 'Etc/UTC', session: '24x7', mintick: tick, minmove: 1, pricescale: Math.round(1 / tick), pointvalue: 1, volumetype: 'base', mincontract: 0.000001 };
    }
}

const script = new Indicator(fs.readFileSync(scriptPath, 'utf8'));
for (const t of sets) {
    const at = t.lastIndexOf('='), raw = t.slice(at + 1);
    script.input[t.slice(0, at)] = raw === 'true' ? true : raw === 'false' ? false : Number.isNaN(Number(raw)) ? raw : Number(raw);
}
const pine = new PineTS(new LocalProvider(), coin, TF, Number(lastN));
pine.setAlertMode('all');
pine.setMaxLoops(1e9);
const ctx = await pine.run(script);
const value = ctx.plots['__tables__'].data.at(-1).value, table = Array.isArray(value) ? value.at(-1) : value;
const alerts = (ctx.alerts ?? []).map((a) => ({ time: a.time, message: a.message }));
fs.writeFileSync(outPath, JSON.stringify({ columns: table.columns, merges: table.merges, cells: table.cells, warnings: ctx.warnings ?? [], alerts }, (k, v) => (typeof v === 'bigint' ? String(v) : v)));
