import os

with open('live_trades_28_sim_data.js', 'r', encoding='utf-8') as f:
    data_js = f.read()

with open('visual_trade_simulator.html', 'r', encoding='utf-8') as f:
    html = f.read()

s_start = html.rfind('<script>') + len('<script>')
s_end = html.rfind('</script>')
script_code = html[s_start:s_end]

test_code = """
const window = {};
""" + data_js + """

const elements = {};
function makeEl(id) {
    return {
        id: id,
        innerText: '',
        innerHTML: '',
        value: '',
        style: {},
        classList: { add: () => {}, remove: () => {} },
        appendChild: () => {},
        querySelector: () => ({ innerText: '' }),
        querySelectorAll: () => [],
        clientWidth: 960,
        clientHeight: 520,
        disabled: false,
        getContext: () => ({
            clearRect: () => {},
            save: () => {},
            restore: () => {},
            fillRect: () => {},
            strokeRect: () => {},
            beginPath: () => {},
            moveTo: () => {},
            lineTo: () => {},
            stroke: () => {},
            fill: () => {},
            arc: () => {},
            fillText: () => {},
            measureText: () => ({ width: 100 }),
            setLineDash: () => {}
        })
    };
}

const document = {
    getElementById: (id) => {
        if (!elements[id]) elements[id] = makeEl(id);
        return elements[id];
    },
    querySelectorAll: (sel) => [makeEl('c0'), makeEl('c1'), makeEl('c2'), makeEl('c3'), makeEl('c4')],
    createElement: (tag) => makeEl('tag_' + tag)
};

window.addEventListener = () => {};

const LightweightCharts = {
    createChart: () => ({
        addCandlestickSeries: () => ({
            setData: () => {},
            setMarkers: () => {},
            createPriceLine: () => ({}),
            removePriceLine: () => ({}),
            priceToCoordinate: (p) => 250
        }),
        timeScale: () => ({
            subscribeVisibleTimeRangeChange: () => {},
            fitContent: () => {},
            timeToCoordinate: (t) => 300
        }),
        applyOptions: () => {}
    })
};

""" + script_code + """

initChart();
switchDataset('LIVE');

console.log('✅ allTrades count:', allTrades.length);
console.log('✅ filteredTrades count:', filteredTrades.length);
console.log('✅ Current trade header:', document.getElementById('trade-header-title').innerText);
console.log('✅ KPI total:', document.getElementById('kpi-total').innerText);
console.log('✅ KPI WR:', document.getElementById('count-win').innerText, 'Win /', document.getElementById('count-loss').innerText, 'Loss');
console.log('✅ Banner decision:', document.getElementById('badge-old-decision').innerText);

drawPredictionBox();
console.log('✅ drawPredictionBox executed cleanly without errors!');
"""

with open('scratch/test_flow.js', 'w', encoding='utf-8') as f:
    f.write(test_code)

print('Written scratch/test_flow.js successfully')
