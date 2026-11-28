const test = require('node:test');
const assert = require('node:assert/strict');
const { load, service } = require('./harness.cjs');

const settle = () => new Promise((resolve) => setTimeout(resolve, 0));
const snapshot = (services = [service()]) => ({
  config: { settings: {}, groups: [], services, session: { running: [] } },
  runtime: {},
  meta: { kube: { current: '', contexts: [] } },
});

function observed() {
  const sandbox = load();
  const renders = [];
  sandbox.Store.subscribe((state) => renders.push(state.config.services.map((s) => s.name)));
  return { sandbox, renders };
}

test('a burst of changes renders once', async () => {
  const { sandbox, renders } = observed();
  sandbox.Store.replace(snapshot());
  sandbox.Store.ui({ search: 'db' });
  sandbox.Store.refresh();
  await settle();
  assert.equal(renders.length, 1);
});

test('nothing renders while the window is hidden; showing it renders the latest state once', async () => {
  const { sandbox, renders } = observed();
  const { Store, document } = sandbox;
  document.setHidden(true);
  for (let i = 0; i < 50; i++) Store.replace(snapshot([service({ name: `db-${i}` })]));
  Store.refresh();
  await settle();
  assert.equal(renders.length, 0, 'a hidden page must not rebuild its markup');
  assert.equal(Store.state.config.services[0].name, 'db-49', 'the state itself stays current');

  document.setHidden(false);
  await settle();
  assert.deepEqual(renders, [['db-49']]);

  document.setHidden(true);
  document.setHidden(false);
  await settle();
  assert.equal(renders.length, 1, 'showing an unchanged page does not render again');
});
