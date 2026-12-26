// Options given as plain words are shown the way people write them.
const WORDS = {
  auto: 'Detect automatically', Auto: 'Automatic', csv: 'CSV', json: 'JSON', jsonl: 'JSON Lines', xml: 'XML', pdf: 'PDF', html: 'HTML', sum: 'Total', mean: 'Average', min: 'Smallest', max: 'Largest', len: 'Count',
  String: 'Text', Int64: 'Whole number', Float64: 'Decimal number', Boolean: 'True or false', Datetime: 'Date and time',
}
const spelled = (text) => WORDS[text] ?? (/^[a-z]+$/.test(text) ? text[0].toUpperCase() + text.slice(1) : text)

export const optionOf = (o) => (o && typeof o === 'object' ? { value: o.value, label: o.label ?? String(o.value) } : { value: o, label: spelled(String(o)) })
