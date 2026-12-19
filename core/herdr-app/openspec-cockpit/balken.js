// Gemeinsamer Fortschrittsbalken (#1290, auch für #1282): ein durchgehender Balken, nie je Schritt einzeln. Rein, rechnet nur.
export const LEGENDE = "grün = fertig · gestreift = in Arbeit · grau = offen";

// { fertig, inArbeit, gesamt } -> { teile: [{ art: "fertig"|"arbeit"|"offen", n }], text, hilfe }; Anteile nur für n > 0.
export function balken({ fertig = 0, inArbeit = 0, gesamt = 0 } = {}) {
  const offen = Math.max(0, gesamt - fertig - inArbeit);
  const teile = [["fertig", fertig], ["arbeit", inArbeit], ["offen", offen]].filter(([, n]) => n > 0).map(([art, n]) => ({ art, n }));
  return { teile, text: gesamt > 0 ? `${fertig} von ${gesamt} fertig` : "noch keine Teile",
    hilfe: [`${fertig} fertig, ${inArbeit} in Arbeit, ${offen} offen`, LEGENDE] };
}
