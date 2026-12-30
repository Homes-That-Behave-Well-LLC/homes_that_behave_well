// Permission Change Impact Review (WP-24; DL-239 clause 8): the words of the confirmation the
// household sees before a change removes access somebody has now. What is lost comes from the
// backend, which refuses the change until exactly this review is confirmed.

import { functionName } from "./settings.js";
import { STRINGS } from "./strings.js";

const R = STRINGS.accessReview;

// Not an error: the administrator kept the access, so nothing was sent again.
export const REVIEW_DECLINED = "access_review_declined";

function line(person) {
  const who = person.name ?? R.guest;
  const names = (...lost) => person.capabilities.filter((c) => c.lost.join() === lost.join()).map(functionName);
  const both = names("view", "control");
  const viewed = names("view");
  const controlled = names("control");
  return [
    `${who}:`,
    both.length ? R.noAccess(both) : "",
    viewed.length ? R.noView(viewed) : "",
    controlled.length ? R.noControl(controlled) : "",
    person.connections.length ? R.connections(person.connections.map((id) => functionName(person.capabilities.find((c) => c.function === id) ?? { function: id }))) : "",
    person.agent ? R.agent : "",
    person.caretaker_for.length ? R.caretaker(person.caretaker_for) : "",
  ]
    .filter(Boolean)
    .join(" ");
}

// Where a capability that is being taken away is set up now (DL-273).
function whereLine(held) {
  const places = [...(held.home ? [R.whereHome] : []), ...held.places.map(R.wherePlace), ...held.people.map(R.wherePerson)];
  return places.length ? [R.where(functionName(held), places)] : [];
}

export function accessReviewContent(review) {
  return { title: R.title, message: R.message, details: [...(review.where ?? []).flatMap(whereLine), ...review.people.map(line)], cancel: R.cancel, confirm: R.confirm };
}

// Send a change; when the backend answers with a review, ask, then send it again naming the
// review that was confirmed. Asked again if what would be lost has changed meanwhile.
export async function withAccessReview(send, ask) {
  let confirmed = null;
  for (;;) {
    const answer = await send(confirmed);
    if (!answer || !answer.access_review) {
      return answer;
    }
    if (!(await ask(accessReviewContent(answer.access_review)))) {
      throw { code: REVIEW_DECLINED };
    }
    confirmed = answer.access_review.digest;
  }
}
