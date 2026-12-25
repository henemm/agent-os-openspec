// Abruf der offenen Epics für die Ansicht „Produkte“ (#1137): eine einzige lesende GraphQL-Suche über `gh`.
import { exec } from "herdr";

const ABFRAGE = `query {
  search(query: "user:henemm label:epic state:open is:issue", type: ISSUE, first: 100) {
    nodes { ... on Issue { number title repository { name } subIssuesSummary { total completed }
      subIssues(first: 100) { nodes { number } } } }
  }
}`;

// Liefert den Antworttext von `gh api graphql`; wirft, wenn `gh` nicht startet oder mit Fehler endet.
export async function epicsLaden() {
  const r = await exec("gh", ["api", "graphql", "-f", `query=${ABFRAGE}`], { timeout: 30000 });
  if (!r || r.code !== 0) throw new Error(`gh endete mit Code ${r?.code}`);
  return r.stdout;
}
