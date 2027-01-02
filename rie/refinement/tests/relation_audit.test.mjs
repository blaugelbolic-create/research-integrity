import assert from 'node:assert/strict';
import {
  auditRelations,
  minimalDistinguishingPremises,
  quantifyPopulation,
} from '../relation_audit.mjs';

const names = ['P', 'Q'];
const pairCodes = ['00', '01', '10', '11'];
const worlds = pairCodes.map((pair, index) => ({
  id: `w${index}`,
  values: {P: pair[0] === '1', Q: pair[1] === '1'},
}));
const provenance = {
  source: 'urn:fixture:source',
  actor: 'reviewer-1',
  time: '2027-01-01',
  scope: 'fixture-scope',
};
const context = {...provenance};

// Deliberately independent test oracle: filter assignments directly, then
// derive each relation from the resulting pair set.
function exhaustiveOracle(model, constraints = []) {
  const matching = [];
  for (const world of model) {
    let accepted = true;
    for (const constraint of constraints) {
      for (const [name, value] of Object.entries(constraint)) {
        if (world.values[name] !== value) accepted = false;
      }
    }
    if (accepted) matching.push(world);
  }
  const firstWitness = new Map();
  matching.forEach(world => {
    const code = `${+world.values.P}${+world.values.Q}`;
    if (!firstWitness.has(code)) firstWitness.set(code, world.id);
  });
  const pairs = pairCodes.filter(code => firstWitness.has(code));
  const set = new Set(pairs);
  const relations = pairs.length ? {
    equivalent: pairs.every(code => code[0] === code[1]),
    incompatible: !set.has('11'),
    pImpliesQ: !set.has('10'),
    qImpliesP: !set.has('01'),
    exhaustive: !set.has('00'),
    independentCoexistence: pairCodes.every(code => set.has(code)),
  } : null;
  return {
    pairs,
    witnesses: pairs.map(pair => ({pair, worldId: firstWitness.get(pair)})),
    relations,
  };
}

function premise(id, literals, origin = provenance) {
  return {id, literals, provenance: {...origin}};
}

for (let mask = 0; mask < 1 << pairCodes.length; mask++) {
  const selected = worlds.filter((_, index) => mask & (1 << index));
  const actual = auditRelations({worlds: selected, propositions: names});
  const expected = exhaustiveOracle(selected);
  assert.deepEqual(actual.truthPairs, expected.pairs, `pair subset ${mask}`);
  assert.deepEqual(actual.witnesses, expected.witnesses, `witness subset ${mask}`);
  assert.deepEqual(actual.relations, expected.relations, `relation subset ${mask}`);
  assert.equal(actual.state, selected.length ? 'FINITE_MODEL' : 'EMPTY_POPULATION');
  assert.equal(actual.premiseStatus, 'NO_ADJUDICABLE_PREMISE');
}

{
  const all = auditRelations({worlds, propositions: names});
  assert.deepEqual(all.truthPairs, pairCodes);
  assert.equal(all.relations.independentCoexistence, true);

  const asymmetric = auditRelations({
    worlds: worlds.filter(world => world.values.Q),
    propositions: names,
  });
  assert.deepEqual(asymmetric.truthPairs, ['01', '11']);
  assert.equal(asymmetric.relations.pImpliesQ, true);
  assert.equal(asymmetric.relations.qImpliesP, false);
  assert.equal(asymmetric.relations.exhaustive, true);
}

{
  const emptyPopulation = quantifyPopulation({
    id: 'empty-population',
    population: [],
    propositions: {
      P: {field: 'p', quantifier: 'forall'},
      Q: {field: 'q', quantifier: 'exists'},
    },
  });
  assert.deepEqual(emptyPopulation.values, {P: true, Q: false});
  assert.equal(emptyPopulation.populationSize, 0);
  assert.equal(auditRelations({worlds: [], propositions: names}).state, 'EMPTY_POPULATION');
  const quantified = quantifyPopulation({
    id: 'nonempty-population',
    population: [{p: true, q: false}, {p: false, q: true}],
    propositions: {
      P: {field: 'p', quantifier: 'forall'},
      Q: {field: 'q', quantifier: 'exists'},
    },
  });
  assert.deepEqual(quantified.values, {P: false, Q: true});
  assert.deepEqual(
    auditRelations({worlds: [quantified], propositions: names}).truthPairs,
    ['01'],
  );

  const emptyModel = auditRelations({
    worlds,
    propositions: names,
    premises: [
      premise('p-true', {P: true}),
      premise('p-false', {P: false}),
    ],
    activePremiseIds: ['p-true', 'p-false'],
    context,
  });
  assert.equal(emptyModel.state, 'EMPTY_ADMISSIBLE_MODEL');
  assert.deepEqual(emptyModel.truthPairs, []);
  assert.equal(emptyModel.relations, null);
}

{
  const scopePremise = premise('p-true', {P: true});
  const sameScope = auditRelations({
    worlds, propositions: names, premises: [scopePremise],
    activePremiseIds: ['p-true'], context,
  });
  const changedScope = auditRelations({
    worlds, propositions: names, premises: [scopePremise],
    activePremiseIds: ['p-true'], context: {...context, scope: 'other-scope'},
  });
  assert.deepEqual(changedScope.truthPairs, sameScope.truthPairs);
  assert.equal(sameScope.premiseStatus, 'ALL_ACTIVE_PREMISES_ADJUDICABLE');
  assert.equal(changedScope.premiseStatus, 'NO_ADJUDICABLE_PREMISE');
  assert.equal(changedScope.premiseAudit[0].validity.scope, false);
  for (const field of ['source', 'actor', 'time', 'scope']) {
    const mismatch = auditRelations({
      worlds,
      propositions: names,
      premises: [scopePremise],
      activePremiseIds: ['p-true'],
      context: {...context, [field]: `different-${field}`},
    });
    assert.equal(mismatch.premiseAudit[0].validity[field], false);
    assert.deepEqual(mismatch.truthPairs, sameScope.truthPairs);
  }
  const missingProvenance = auditRelations({
    worlds,
    propositions: names,
    premises: [{id: 'unverified-p', literals: {P: true}}],
    activePremiseIds: ['unverified-p'],
    context,
  });
  assert.equal(missingProvenance.premiseStatus, 'NO_ADJUDICABLE_PREMISE');
  assert.equal(missingProvenance.premiseAudit[0].validity.source, false);
  assert.deepEqual(missingProvenance.truthPairs, sameScope.truthPairs);
}

{
  const shared = [
    premise('p-true', {P: true}),
    premise('q-false', {Q: false}),
  ];
  const sharedResult = auditRelations({
    worlds, propositions: names, premises: shared,
    activePremiseIds: ['p-true', 'q-false'], context,
  });
  assert.deepEqual(sharedResult.truthPairs, ['10']);
  assert.deepEqual(sharedResult.sharedProvenance, [{
    source: provenance.source,
    premiseIds: ['p-true', 'q-false'],
  }]);

  const distinct = shared.map((item, index) => premise(
    item.id, item.literals, {...provenance, source: `urn:source:${index}`},
  ));
  const distinctResult = auditRelations({
    worlds, propositions: names, premises: distinct,
    activePremiseIds: ['p-true', 'q-false'],
    context: {...context, source: 'unused-context-source'},
  });
  assert.deepEqual(distinctResult.truthPairs, sharedResult.truthPairs);
  assert.deepEqual(distinctResult.relations, sharedResult.relations);
  assert.deepEqual(distinctResult.sharedProvenance, []);
  assert.equal(distinctResult.premiseStatus, 'NO_ADJUDICABLE_PREMISE');
}

{
  const qTrue = premise('q-true', {Q: true});
  const pTrue = premise('p-true', {P: true});
  const premises = [pTrue, qTrue];
  const withPremise = auditRelations({
    worlds, propositions: names, premises, activePremiseIds: ['q-true'],
  });
  const removed = auditRelations({worlds, propositions: names, premises});
  const readded = auditRelations({
    worlds, propositions: names, premises, activePremiseIds: ['q-true'],
  });
  assert.deepEqual(removed.truthPairs, pairCodes);
  assert.deepEqual(readded.truthPairs, withPremise.truthPairs);
  assert.deepEqual(withPremise.truthPairs, ['01', '11']);

  const minimal = minimalDistinguishingPremises({
    worlds, propositions: names, premises, targetPair: '10',
  });
  assert.equal(minimal.state, 'FOUND');
  assert.deepEqual(minimal.premiseIds, ['q-true']);
  assert.deepEqual(minimal.baselineWitnesses, [{pair: '10', worldId: 'w2'}]);
  assert.deepEqual(minimal.remainingWitnesses.map(item => item.pair), ['01', '11']);
}

{
  const restrictions = [
    premise('p-true', {P: true}),
    premise('q-false', {Q: false}),
  ];
  for (let mask = 0; mask < 1 << restrictions.length; mask++) {
    const activePremiseIds = restrictions
      .filter((_, index) => mask & (1 << index))
      .map(item => item.id);
    const result = auditRelations({
      worlds, propositions: names, premises: restrictions, activePremiseIds,
    });
    assert.notEqual(result.state, 'EMPTY_ADMISSIBLE_MODEL');
    for (let next = 0; next < restrictions.length; next++) {
      if (mask & (1 << next)) continue;
      const expanded = auditRelations({
        worlds,
        propositions: names,
        premises: restrictions,
        activePremiseIds: [...activePremiseIds, restrictions[next].id],
      });
      assert(expanded.truthPairs.every(pair => result.truthPairs.includes(pair)));
    }
  }
}

{
  const equivalentPairs = ['00', '11'];
  const implicationPairs = ['00', '01', '11'];
  const coarseCompatibility = pairs => pairs.includes('11') ? 'compatible' : 'incompatible';
  const equivalent = auditRelations({
    worlds: worlds.filter(world =>
      equivalentPairs.includes(`${+world.values.P}${+world.values.Q}`)),
    propositions: names,
  });
  const implication = auditRelations({
    worlds: worlds.filter(world =>
      implicationPairs.includes(`${+world.values.P}${+world.values.Q}`)),
    propositions: names,
  });
  assert.equal(coarseCompatibility(equivalent.truthPairs), 'compatible');
  assert.equal(coarseCompatibility(implication.truthPairs), 'compatible');
  assert.equal(equivalent.relations.equivalent, true);
  assert.equal(implication.relations.equivalent, false);
  assert.equal(equivalent.relations.qImpliesP, true);
  assert.equal(implication.relations.qImpliesP, false);
}

{
  const actual = auditRelations({worlds, propositions: names});
  const expected = exhaustiveOracle(worlds);
  const corruptedImplementation = {
    ...actual,
    truthPairs: actual.truthPairs.filter(pair => pair !== '10'),
  };
  const corruptedLabel = {...actual.relations, equivalent: true};
  assert.notDeepEqual(corruptedImplementation.truthPairs, expected.pairs);
  assert.notDeepEqual(corruptedLabel, expected.relations);
}

assert.throws(() => auditRelations({
  worlds: [{id: 'bad', values: {P: 'true', Q: false}}],
  propositions: names,
}));
assert.throws(() => auditRelations({worlds, propositions: ['P']}));
assert.throws(() => quantifyPopulation({
  id: 'bad-population',
  population: [{p: 'true'}],
  propositions: {P: {field: 'p', quantifier: 'forall'}, Q: {field: 'q', quantifier: 'exists'}},
}));

console.log('Finite relation audit: 16 truth-pair subsets and premise/provenance controls passed.');
