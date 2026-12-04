export const statisticLabels = {
  mean: 'Mean (Annual Average)',
  p90: '90th Percentile (Risk)',
  sd: 'Std. Deviation (Variability)',
  cv: 'CV % (Instability)',
};

export function createStatisticControl(name, selected, onChange) {
  const group = document.createElement('div');
  group.className = 'gl-wepp-stat';
  group.setAttribute('role', 'radiogroup');
  group.setAttribute('aria-label', 'Statistic');
  const heading = document.createElement('div');
  heading.className = 'gl-wepp-stat__label';
  heading.textContent = 'Statistic';
  const options = document.createElement('div');
  options.className = 'gl-wepp-stat__options';
  for (const [key, text] of Object.entries(statisticLabels)) {
    const label = document.createElement('label');
    const input = document.createElement('input');
    input.type = 'radio';
    input.name = name;
    input.value = key;
    input.checked = key === selected;
    input.addEventListener('change', () => { if (input.checked) onChange(key); });
    label.append(input, ' ' + text);
    options.append(label);
  }
  group.append(heading, options);
  return group;
}
