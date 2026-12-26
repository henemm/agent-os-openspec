// Sitzung finden (#1652): Dieser Mod trägt nur die Einträge der Befehlssuche (`palette` in mod.json, vom Cockpit geschrieben).
// Die leere Ansicht braucht es, weil `herdr-app check` einen Ordner ohne main.js ablehnt.
import { View, div } from "gpui-kit";

export default class OpenspecSitzung extends View {
  render() {
    return div();
  }
}
