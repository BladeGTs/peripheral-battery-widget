const fs = require('fs');
const vm = require('vm');
const assert = require('assert');
const path = require('path');
const source = path.join(__dirname, '../package/contents/ui/Status.js');
const context = {};
vm.createContext(context);
if (fs.existsSync(source)) vm.runInContext(fs.readFileSync(source, 'utf8').replace('.pragma library', ''), context);
assert.strictEqual(typeof context.chargeText, 'function', 'charge formatting is not implemented');
assert.strictEqual(context.chargeText({percentage: 0, status:'discharging'}), '0%');
assert.strictEqual(context.chargeText({percentage: 42, status:'charging'}), '42%');
assert.strictEqual(context.isLow({percentage: 20, status:'discharging'}), true);
assert.strictEqual(context.isLow({percentage: 21, status:'discharging'}), false);
assert.strictEqual(context.isLow({percentage: 12, status:'charging'}), true);
for (const status of ['offline','timeout','error']) {
    assert.strictEqual(context.chargeText({percentage: 98, status}), '—');
}
for (const percentage of [null, -1, 101, '43', true, NaN]) {
    assert.strictEqual(context.chargeText({percentage, status:'full'}), '—');
}
assert.strictEqual(context.parse('not json', 0).devices[0].status, 'error');
assert.strictEqual(context.parse('{"version":1,"devices":[]}', 0).devices[0].percentage, null);
const payload = {version:1, updated_at:'2026-11-27T10:00:00Z', devices:[
    {id:'mouse',percentage:100,status:'full'}, {id:'headset',percentage:43,status:'discharging'}]};
assert.strictEqual(context.chargeText(context.parse(JSON.stringify(payload), Date.parse('2026-11-27T10:00:05Z')).devices[0]), '100%');
assert.strictEqual(context.chargeText(context.parse(JSON.stringify(payload), Date.parse('2026-11-27T10:05:00Z')).devices[0]), '—');
assert.strictEqual(context.stateText('charging'), 'Заряжается');
console.log('PASS: charge formatting, zero, threshold, charging, offline, malformed and stale snapshots');
const tipData = context.empty();
tipData.devices[0].percentage = 100;
tipData.devices[0].status = 'full';
tipData.devices[1].percentage = 43;
tipData.devices[1].status = 'discharging';
assert.strictEqual(context.tooltip(tipData),
    '🖱 Logitech G502 X LIGHTSPEED\n100% · Полностью заряжено\n' +
    '🎧 Logitech PRO X 2 LIGHTSPEED\n43% · От аккумулятора\n' +
    'Нажмите, чтобы обновить');
tipData.devices[0].error = 'Нет доступа <hidraw> & USB';
assert(context.tooltip(tipData).includes('\nНет доступа <hidraw> & USB\n'));
console.log('PASS: tooltip uses real line breaks and plain error text');
tipData.devices[0].error = null;
assert(context.isCharging({percentage:0, status:'charging'}));
assert(!context.isCharging({percentage:null, status:'charging'}));
assert(!context.isCharging({percentage:100, status:'full'}));
assert(!context.isCharging({percentage:43, status:'offline'}));
assert.strictEqual(context.chargeText({percentage:42,status:'charging'}),
                   context.chargeText({percentage:42,status:'discharging'}));
const now = Date.parse('2026-11-27T10:00:05Z');
payload.busy = true;
payload.devices[0].updated_at = '2026-11-27T09:59:00Z';
payload.devices[1].updated_at = null;
const partial = context.parse(JSON.stringify(payload), now);
assert(partial.busy);
assert.strictEqual(partial.devices[1].percentage, null);
assert.strictEqual(partial.devices[0].percentage, 100);
payload.devices[1].updated_at = payload.updated_at;
const fresh = context.parse(JSON.stringify(payload), now);
assert.strictEqual(context.expire(fresh, now), fresh);
assert(context.tooltip(fresh).includes(new Date(payload.devices[0].updated_at).toLocaleTimeString()));
assert(context.tooltip(fresh).includes(new Date(payload.devices[1].updated_at).toLocaleTimeString()));
const expired = context.expire(fresh, now + 60000);
assert.strictEqual(expired.devices[0].status, 'timeout');
assert.strictEqual(expired.devices[1].percentage, 43);
assert.strictEqual(fresh.devices[0].percentage, 100);
payload.devices[0].updated_at = '2026-11-27T09:50:00Z';
const mixed = context.parse(JSON.stringify(payload), now);
assert.strictEqual(mixed.devices[0].status, 'timeout');
assert.strictEqual(mixed.devices[1].percentage, 43);
console.log('PASS: independent freshness, partial snapshots, tooltip times and charging overlay');
