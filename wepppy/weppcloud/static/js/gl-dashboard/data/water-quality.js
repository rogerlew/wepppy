// The daily publisher validates the full calendar and OFE/layer keys against the native controls.
export const WQ_KEY = 'omni-water-quality';
export class WaterQualityReadError extends Error {}
const dataset = 'wepp/output/interchange/H.wq.daily.parquet';
export const measures = [
  { key: 'runoff_n', label: 'Nitrate-N in surface runoff', nutrient: 'N' },
  { key: 'sediment_n', label: 'Organic N carried by sediment', nutrient: 'N' },
  { key: 'vertical_n', label: 'Nitrate-N below the soil profile', nutrient: 'N', bottom: true },
  { key: 'runoff_p', label: 'Labile P in surface runoff', nutrient: 'P' },
  { key: 'sediment_p', label: 'P carried by sediment', nutrient: 'P', sql: '(sediment_mineral_p + sediment_organic_p)' },
  { key: 'vertical_p', label: 'Labile P below the soil profile', nutrient: 'P', bottom: true },
];

const daysIn = year => (year % 4 === 0 && (year % 100 !== 0 || year % 400 === 0) ? 366 : 365);
export const formatFlux = value => Number(value.toPrecision(4)).toString();

function positiveId(value) {
  if (!Number.isSafeInteger(value) || value < 1) throw new Error('Invalid chemistry coordinates.');
  return value;
}

// Share one expression among hillslopes with the same shape. SQL inputs are only
// checked integer coordinates or fields from the fixed measure list above.
function byShape(shapes, expression) {
  const groups = new Map();
  for (const [hill, layers] of shapes) {
    const result = expression(layers);
    if (!groups.has(result)) groups.set(result, []);
    groups.get(result).push(hill);
  }
  if (groups.size === 1) return String(groups.keys().next().value);
  const clauses = Array.from(groups, ([result, ids]) => 'WHEN wepp_id IN (' + ids.join(',') + ') THEN ' + result);
  return '(CASE ' + clauses.join(' ') + ' END)';
}

export function annualPayload(shapes, year, measure) {
  if (!Number.isInteger(year) || year < 1 || year > 9999 || !measures.includes(measure) || !shapes.size) {
    throw new Error('Invalid water quality selection.');
  }
  const days = daysIn(year);
  const expected = byShape(shapes, layers => layers.length);
  const layer = measure.bottom ? byShape(shapes, layers =>
    layers.every(n => n === layers[0]) ? layers[0] : 'list_extract([' + layers.join(',') + '], ofe_id)') : 1;
  const metric = measure.sql || measure.key;
  const selected = ' FILTER (WHERE soil_layer = ' + layer + ')';
  const value = 'sum(' + metric + ')' + selected;
  // Group first by OFE to validate dimensions and dates, then combine complete
  // OFEs by their areas. DISTINCT returns one window result per hillslope.
  const valid = [
    'count(' + metric + ')' + selected + ' = ' + days,
    'count(*)' + selected + ' = ' + days,
    'count(DISTINCT date)' + selected + ' = ' + days,
    'count(ofe_length * ofe_width)' + selected + ' = ' + days,
    'min(ofe_length)' + selected + ' = max(ofe_length)' + selected,
    'min(ofe_width)' + selected + ' = max(ofe_width)' + selected,
    'min(ofe_length)' + selected + ' > 0',
    'min(ofe_width)' + selected + ' > 0',
  ].join(' AND ');
  const area = 'min(ofe_length * ofe_width)' + selected;
  const hill = ' OVER (PARTITION BY wepp_id)';
  const sql = 'CASE WHEN bool_and(' + valid + ')' + hill + ' AND count(*)' + hill + ' = ' + expected +
    ' AND min(ofe_id)' + hill + ' = 1 AND max(ofe_id)' + hill + ' = ' + expected +
    ' THEN sum((' + value + ') * (' + area + '))' + hill + ' / sum(' + area + ')' + hill + ' END';
  const filters = [{ column: 'date', op: 'BETWEEN', value: [year + '-01-01', year + '-12-31'] }];
  if (!measure.bottom) filters.push({ column: 'soil_layer', op: '=', value: 1 });
  return { datasets: [dataset], columns: ['DISTINCT wepp_id'], group_by: ['wepp_id', 'ofe_id'],
    filters, aggregations: [{ sql, alias: 'flux' }] };
}

export function createWaterQualityData(query, queryScenarioPath) {
  const cache = new Map();
  function once(key, load) {
    if (!cache.has(key)) cache.set(key, load().catch(error => { cache.delete(key); throw error; }));
    return cache.get(key);
  }
  async function records(path, payload) {
    let result;
    try {
      result = await query(payload, path || queryScenarioPath || '');
    } catch (error) {
      // Catalog preparation supplies its own Retry control.
      if (error.name === 'AbortError' || error.code === 'catalog_preparation') throw error;
      throw new WaterQualityReadError('Could not load water quality results.', { cause: error });
    }
    if (!Array.isArray(result?.records) || result.records.length !== result.row_count) {
      throw new WaterQualityReadError('Could not read the water quality summary.');
    }
    return result.records;
  }
  function years(path) {
    return once(JSON.stringify(['years', path]), async () => {
      const rows = await records(path, { datasets: [dataset], columns: ['year(date) AS yr'],
        group_by: ['year(date)'], filters: [{ column: 'soil_layer', op: '=', value: 1 }],
        aggregations: [{ sql: 'count(DISTINCT date)', alias: 'days' }] });
      return rows.filter(r => r.days === daysIn(r.yr)).map(r => r.yr).sort((a, b) => a - b);
    });
  }
  function shape(path) {
    return once(JSON.stringify(['shape', path]), async () => {
      // Read the shape across the validated publication independently of the selected year.
      const rows = await records(path, { datasets: [dataset], group_by: ['wepp_id', 'ofe_id'],
        aggregations: [{ sql: 'max(soil_layer)', alias: 'deepest' }], order_by: ['wepp_id', 'ofe_id'] });
      const result = new Map();
      for (const row of rows) {
        const id = positiveId(row.wepp_id);
        if (!result.has(id)) result.set(id, []);
        const layers = result.get(id);
        if (positiveId(row.ofe_id) !== layers.length + 1) throw new Error('Incomplete chemistry OFE coordinates.');
        layers.push(positiveId(row.deepest));
      }
      return result;
    });
  }
  function values(path, year, measure) {
    return once(JSON.stringify(['values', path, year, measure.key]), async () => {
      const rows = await records(path, annualPayload(await shape(path), year, measure));
      return new Map(rows.filter(row => Number.isFinite(row.flux)).map(row => [row.wepp_id, row.flux]));
    });
  }
  return { years, values };
}
