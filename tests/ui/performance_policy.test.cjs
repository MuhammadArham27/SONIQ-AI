
const test = require('node:test');

const assert = require('node:assert/strict');

const {
    initial,
    fpsStep,
    batteryStep,
    decision
} = require('../../static/performance.js');


test('Normal FPS keeps normal performance', () => {
    let state = initial();

    state = fpsStep(state, 60, 1000);
    state = fpsStep(state, 59, 2000);

    assert.equal(state.low, false);
});


test('A single slow sample does not activate low power', () => {
    const state = fpsStep(initial(), 25, 1000);

    assert.equal(state.low, false);
});


test('Two consecutive slow samples activate low power', () => {
    let state = initial();

    state = fpsStep(state, 30, 1000);
    state = fpsStep(state, 35, 2000);

    assert.equal(state.low, true);
});


test('Normal FPS resets the slow sample counter', () => {
    let state = initial();

    state = fpsStep(state, 30, 1000);
    state = fpsStep(state, 60, 2000);
    state = fpsStep(state, 30, 3000);

    assert.equal(state.low, false);
});


test('Recovery is blocked during the cooldown', () => {
    let state = initial();

    state = fpsStep(state, 30, 1000);
    state = fpsStep(state, 30, 2000);

    state = fpsStep(state, 60, 10000);
    state = fpsStep(state, 60, 20000);
    state = fpsStep(state, 60, 30000);

    assert.equal(state.low, true);
});


test('Sustained FPS recovery restores normal mode', () => {
    let state = initial();

    state = fpsStep(state, 30, 1000);
    state = fpsStep(state, 30, 2000);

    state = fpsStep(state, 60, 63000);
    state = fpsStep(state, 60, 78000);
    state = fpsStep(state, 60, 93000);

    assert.equal(state.low, false);
});


test('Low battery activates power saving', () => {
    assert.equal(
        batteryStep(false, 0.20, false),
        true
    );
});


test('Battery recovery threshold prevents oscillation', () => {
    assert.equal(
        batteryStep(true, 0.30, false),
        true
    );

    assert.equal(
        batteryStep(true, 0.36, false),
        false
    );
});


test('Charging disables battery-triggered low power', () => {
    assert.equal(
        batteryStep(true, 0.15, true),
        false
    );
});


test('Manual low power overrides automatic policy', () => {
    assert.equal(
        decision('low', false, false).low,
        true
    );
});


test('Manual normal mode overrides automatic policy', () => {
    assert.equal(
        decision('normal', true, true).low,
        false
    );
});


test('Automatic mode handles battery and FPS triggers', () => {
    assert.equal(
        decision('auto', true, false).reason,
        'battery'
    );

    assert.equal(
        decision('auto', false, true).reason,
        'low-fps'
    );

    assert.equal(
        decision('auto', false, false).low,
        false
    );
});


test('Invalid FPS measurements cannot trigger low power', () => {
    let state = initial();

    state = fpsStep(state, NaN, 1000);
    state = fpsStep(state, 0, 2000);

    assert.equal(state.low, false);
});


test('Unavailable battery information does not trigger low power', () => {
    assert.equal(
        batteryStep(false, undefined, false),
        false
    );
});
