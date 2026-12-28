// Weekly meetings use local clock times. Registration deadlines are separate UTC instants.
export const periods = [
  ["06:45", "07:30"], ["07:30", "08:15"], ["08:25", "09:10"], ["09:20", "10:05"],
  ["10:15", "11:00"], ["11:00", "11:45"], ["12:30", "13:15"], ["13:15", "14:00"],
  ["14:10", "14:55"], ["15:05", "15:50"], ["16:00", "16:45"], ["16:45", "17:30"],
  ["17:45", "18:30"], ["18:30", "19:15"],
].map(([start, end], index) => ({ number: index + 1, shift: Math.floor(index / 6), start, end }));

export function periodTimes(first, last) {
  if (!first || !last || first.shift !== last.shift || first.number > last.number) return null;
  return { start_time: first.start, end_time: last.end };
}
