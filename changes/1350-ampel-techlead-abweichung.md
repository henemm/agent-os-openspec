bump: patch

### Fixed — Ampel bleibt grün bei technischer Abweichung mit Tech-Lead-Freigabe (#1350)

- Der `po-briefer` setzt die Ampel nicht mehr auf rot, wenn eine rein technische Abweichung in der Spec unter „Abweichungen“ mit Begründung als vom Tech Lead bzw. Leitstand freigegeben steht. Rot bleibt bei Fachlichem, Produktivdaten, sichtbarer Wirkung oder fehlender Freigabe in der Spec.
- Auslöser: #90 (flash-u_ontologie) musste trotz reiner Technikentscheidung vom PO freigegeben werden.
