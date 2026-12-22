// Canonical location data lives in data/geography.json. The build, browser,
// and tests initialise this shared projection before rendering.
export let places = {}
export function setPlaces(value) {
  places = value
}
