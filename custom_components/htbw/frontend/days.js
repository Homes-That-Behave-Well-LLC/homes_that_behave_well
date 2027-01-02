// A stored day is a calendar day, whatever the time zone of the browser.
export function dayText(day) {
  const [year, month, date] = day.split("-").map(Number);
  return new Date(year, month - 1, date).toLocaleDateString();
}
