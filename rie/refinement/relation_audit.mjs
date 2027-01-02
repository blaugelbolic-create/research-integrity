// Exact proposition relations over a caller-supplied finite possible-world model.
const PAIRS = ['00', '01', '10', '11'];
const PROVENANCE_FIELDS = ['source', 'actor', 'time', 'scope'];
const record = value => value !== null && typeof value === 'object' && !Array.isArray(value);
const nonempty = value => typeof value === 'string' && value.trim() !== '';

function validate({worlds, propositions, premises, activePremiseIds, context}) {
  if (!Array.isArray(worlds) || !Array.isArray(propositions) ||
      propositions.length !== 2 || !propositions.every(nonempty) ||
      new Set(propositions).size !== 2) {
    throw new Error('worlds and two distinct proposition names are required');
  }
  if (!Array.isArray(premises) || !Array.isArray(activePremiseIds) ||
      new Set(activePremiseIds).size !== activePremiseIds.length) {
    throw new Error('premises and unique active premise IDs are required');
  }
  if (context !== undefined && (!record(context) ||
      PROVENANCE_FIELDS.some(field =>
        !Object.hasOwn(context, field) || !nonempty(context[field])))) {
    throw new Error('context must specify source, actor, time, and scope');
  }

  const worldIds = new Set();
  for (const world of worlds) {
    if (!record(world) || !nonempty(world.id) || worldIds.has(world.id) ||
        !record(world.values) ||
        propositions.some(name =>
          !Object.hasOwn(world.values, name) || typeof world.values[name] !== 'boolean')) {
      throw new Error('each world needs a unique ID and Boolean proposition values');
    }
    worldIds.add(world.id);
  }

  const premiseIds = new Set();
  for (const premise of premises) {
    if (!record(premise) || !nonempty(premise.id) || premiseIds.has(premise.id) ||
        !record(premise.literals) || Object.keys(premise.literals).length === 0 ||
        Object.keys(premise.literals).some(name =>
            !propositions.includes(name) || !Object.hasOwn(premise.literals, name) ||
            typeof premise.literals[name] !== 'boolean') ||
        (premise.provenance !== undefined && !record(premise.provenance)) ||
        PROVENANCE_FIELDS.some(field => premise.provenance?.[field] !== undefined &&
          !nonempty(premise.provenance[field]))) {
      throw new Error('each premise needs a unique ID and Boolean literals');
    }
    premiseIds.add(premise.id);
  }
  if (activePremiseIds.some(id => !premiseIds.has(id))) {
    throw new Error('active premise ID is unknown');
  }
}

function relationFacts(pairs) {
  if (!pairs.length) return null;
  const present = new Set(pairs);
  return {
    equivalent: pairs.every(pair => pair[0] === pair[1]),
    incompatible: !present.has('11'),
    pImpliesQ: !present.has('10'),
    qImpliesP: !present.has('01'),
    exhaustive: !present.has('00'),
    independentCoexistence: PAIRS.every(pair => present.has(pair)),
  };
}

export function auditRelations({
  worlds,
  propositions,
  premises = [],
  activePremiseIds = [],
  context,
}) {
  validate({worlds, propositions, premises, activePremiseIds, context});
  const active = activePremiseIds.map(id => premises.find(premise => premise.id === id));
  const admissible = worlds.filter(world => active.every(premise =>
    Object.entries(premise.literals).every(([name, value]) => world.values[name] === value)));

  const witnesses = new Map();
  for (const world of admissible) {
    const pair = propositions.map(name => Number(world.values[name])).join('');
    if (!witnesses.has(pair)) witnesses.set(pair, world.id);
  }
  const truthPairs = PAIRS.filter(pair => witnesses.has(pair));
  const premiseAudit = active.map(premise => {
    const validity = Object.fromEntries(PROVENANCE_FIELDS.map(field => [
      field,
      context !== undefined &&
        Object.hasOwn(premise.provenance ?? {}, field) &&
        premise.provenance[field] === context[field],
    ]));
    return {
      id: premise.id,
      applied: true,
      provenance: premise.provenance ?? {},
      validity,
      adjudicable: Object.values(validity).every(Boolean),
    };
  });
  const adjudicableCount = premiseAudit.filter(item => item.adjudicable).length;

  return {
    state: worlds.length === 0
      ? 'EMPTY_POPULATION'
      : admissible.length === 0 ? 'EMPTY_ADMISSIBLE_MODEL' : 'FINITE_MODEL',
    propositions: [...propositions],
    relationScope: 'FINITE_SUPPLIED_MODEL_ONLY',
    truthPairs,
    witnesses: truthPairs.map(pair => ({pair, worldId: witnesses.get(pair)})),
    relations: relationFacts(truthPairs),
    premiseStatus: adjudicableCount === 0
      ? 'NO_ADJUDICABLE_PREMISE'
      : adjudicableCount === premiseAudit.length
        ? 'ALL_ACTIVE_PREMISES_ADJUDICABLE'
        : 'MIXED_ADJUDICABILITY',
    premiseAudit,
    sharedProvenance: [...active.reduce((groups, premise) => {
      const source = premise.provenance?.source;
      if (!nonempty(source)) return groups;
      const ids = groups.get(source) ?? [];
      ids.push(premise.id);
      groups.set(source, ids);
      return groups;
    }, new Map())]
      .filter(([, ids]) => ids.length > 1)
      .map(([source, premiseIds]) => ({source, premiseIds})),
  };
}

export function quantifyPopulation({id, population, propositions}) {
  if (!nonempty(id) || !Array.isArray(population) || !record(propositions) ||
      Object.keys(propositions).length !== 2) {
    throw new Error('ID, finite population, and two quantified propositions are required');
  }
  const values = {};
  for (const [name, spec] of Object.entries(propositions)) {
    if (!nonempty(name) || !record(spec) || !nonempty(spec.field) ||
        !['forall', 'exists'].includes(spec.quantifier) ||
        population.some(person => !record(person) || !Object.hasOwn(person, spec.field) ||
          typeof person[spec.field] !== 'boolean')) {
      throw new Error('quantifiers require Boolean population fields and forall/exists');
    }
    values[name] = spec.quantifier === 'forall'
      ? population.every(person => person[spec.field])
      : population.some(person => person[spec.field]);
  }
  return {id, values, populationSize: population.length};
}

export function minimalDistinguishingPremises({
  worlds,
  propositions,
  premises,
  targetPair,
}) {
  if (!Array.isArray(premises) || premises.length > 16 ||
      !PAIRS.includes(targetPair)) {
    throw new Error('target pair and at most 16 premises are required');
  }
  const baseline = auditRelations({worlds, propositions});
  if (!baseline.truthPairs.includes(targetPair)) {
    return {state: 'TARGET_NOT_IN_BASE_MODEL', targetPair, witnesses: []};
  }

  for (let size = 1; size <= premises.length; size++) {
    for (let mask = 1; mask < (1 << premises.length); mask++) {
      if (popcount(mask) !== size) continue;
      const premiseIds = premises
        .filter((_, index) => mask & (1 << index))
        .map(premise => premise.id);
      const result = auditRelations({worlds, propositions, premises, activePremiseIds: premiseIds});
      if (!result.truthPairs.includes(targetPair)) {
        return {
          state: 'FOUND',
          targetPair,
          premiseIds,
          baselineWitnesses: baseline.witnesses.filter(witness => witness.pair === targetPair),
          remainingWitnesses: result.witnesses,
        };
      }
    }
  }
  return {
    state: 'NOT_DISTINGUISHED',
    targetPair,
    baselineWitnesses: baseline.witnesses.filter(witness => witness.pair === targetPair),
  };
}

function popcount(value) {
  let count = 0;
  for (let bits = value; bits; bits &= bits - 1) count++;
  return count;
}
