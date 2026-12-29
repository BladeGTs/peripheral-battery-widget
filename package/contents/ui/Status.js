.pragma library

function empty(status, error) {
    return {version: 1, updated_at: null, devices: [
        {id: 'mouse', name: 'Logitech G502 X LIGHTSPEED', icon: '🖱', percentage: null, status: status || 'unknown', error: error || null},
        {id: 'headset', name: 'Logitech PRO X 2 LIGHTSPEED', icon: '🎧', percentage: null, status: status || 'unknown', error: error || null}
    ]};
}
function hasCharge(device) {
    return ['discharging','charging','full','unknown'].indexOf(device.status) >= 0
        && typeof device.percentage === 'number' && isFinite(device.percentage)
        && device.percentage >= 0 && device.percentage <= 100;
}
function chargeText(device) {
    return hasCharge(device) ? Math.round(device.percentage) + '%' : '—';
}
function isCharging(device) {
    return hasCharge(device) && device.status === 'charging';
}
function isLow(device) {
    return hasCharge(device) && device.percentage <= 20;
}
function stateText(status) {
    return ({charging:'Заряжается', full:'Полностью заряжено', discharging:'От аккумулятора',
        offline:'Нет связи с устройством', timeout:'Нет ответа', error:'Ошибка чтения', unknown:'Заряд неизвестен'})[status] || 'Заряд неизвестен';
}
function stale(stamp, now) {
    var timestamp = Date.parse(stamp);
    return !isFinite(timestamp) || now - timestamp > 120000 || timestamp - now > 30000;
}
function expire(data, now) {
    var result = data;
    for (var i = 0; i < data.devices.length; i++) {
        var d = data.devices[i];
        if (d.updated_at != null && stale(d.updated_at, now)) {
            if (result === data)
                result = {version: 1, updated_at: data.updated_at, busy: data.busy, devices: data.devices.slice()};
            result.devices[i] = empty('timeout', 'Данные устарели').devices[i];
        }
    }
    return result;
}
function parse(text, now) {
    try {
        var data = JSON.parse(text);
        if (data.version !== 1 || !Array.isArray(data.devices) || data.devices.length !== 2
                || data.devices[0].id !== 'mouse' || data.devices[1].id !== 'headset') {
            return empty('error', 'Некорректный ответ');
        }
        if (stale(data.updated_at, now)) {
            return empty('timeout', 'Данные устарели');
        }
        var result = empty();
        result.updated_at = data.updated_at;
        result.busy = data.busy === true;
        for (var i = 0; i < 2; i++) {
            var stamp = data.devices[i].updated_at;
            if (stamp === null) continue;
            result.devices[i].updated_at = stamp === undefined ? data.updated_at : stamp;
            result.devices[i].percentage = data.devices[i].percentage;
            result.devices[i].status = data.devices[i].status;
            result.devices[i].error = data.devices[i].error || null;
        }
        return expire(result, now);
    } catch (error) {
        return empty('error', 'Не удалось прочитать заряд');
    }
}
function tooltip(data) {
    var lines = [];
    for (var i = 0; i < data.devices.length; i++) {
        var d = data.devices[i];
        lines.push(d.icon + ' ' + d.name + '\n' + chargeText(d) + ' · ' + stateText(d.status)
                   + (d.updated_at ? ' · ' + new Date(d.updated_at).toLocaleTimeString() : '')
                   + (d.error ? '\n' + d.error : ''));
    }
    lines.push('Нажмите, чтобы обновить');
    return lines.join('\n');
}
