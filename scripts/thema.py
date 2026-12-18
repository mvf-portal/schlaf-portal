#!/usr/bin/env python3
"""Alles Themenspezifische der taeglichen Studienauswahl — und sonst nichts.

Diese Datei ist die EINZIGE unter scripts/, die sich von Portal zu Portal
inhaltlich unterscheidet. `update_studies.py` bleibt in allen Portalen
wortgleich und importiert von hier. Wer die Auswahl aendern will, aendert
Text in dieser Datei — keinen Code.

Erzeugt von neues-portal.py aus dem Themenprofil `themen/schlaf.json`.
Weiterentwickelt wird danach hier, nicht im Profil.
"""
from __future__ import annotations

import os

# --------------------------------------------------------------- Kennungen
# NCBI bittet bei automatisierten Zugriffen um eine Tool-Kennung.
NCBI_TOOL = "schlaf-portal"

# ----------------------------------------------------------- Die Suchabfrage
# Zwei Bloecke, die BEIDE zutreffen muessen. Ohne den zweiten spuelt die Abfrage
# Arbeiten herein, die das Thema nur streifen; ohne den ersten kommt beliebige
# Versorgungsliteratur.
#
# Zur Feldwahl: [MeSH Terms] fasst breit, [Majr] verlangt das Haupt-Schlagwort,
# [Title/Abstract] fasst am breitesten, [Title] am engsten. Faustregel aus den
# Schwesterportalen: Steht ein Begriff in fremden Abstracts als blosses Werkzeug
# oder Beiwerk, ist [Title/Abstract] untauglich — dann [Majr]/[Title]. Im
# KI-Portal sank die Trefferzahl dadurch von 605.000 auf 321.000, und erst die
# kleinere Menge handelte tatsaechlich vom Thema.
#
# Vor dem Livegang die Trefferzahl in PubMed nachsehen und hier notieren, damit
# spaetere Aenderungen messbar bleiben.
_THEMA = (
    '(("Sleep Wake Disorders"[Majr] OR "Sleep"[Majr] OR "Sleep '
    'Deprivation"[Majr] OR "Sleep Quality"[Majr] OR "Sleep '
    'Hygiene"[Majr]) NOT "Abstract Supplement"[Title])'
)
_KONTEXT = (
    '("Delivery of Health Care"[MeSH Terms] OR "Health Services"[MeSH Terms] '
    'OR "Quality of Health Care"[MeSH Terms] OR "Patient Care"[MeSH Terms] '
    'OR "Health Policy"[MeSH Terms] OR "Public Health"[MeSH Terms] '
    'OR "health care"[Title/Abstract] OR "health services"[Title/Abstract] '
    'OR "patient outcome*"[Title/Abstract] OR "clinical practice"[Title/Abstract] '
    'OR implementation[Title/Abstract] OR patients[Title/Abstract])'
)
# "Humans"[MeSH] haelt Tier-, Labor- und reine Modellarbeiten heraus.
TERM = os.environ.get(
    "SEARCH_TERM",
    f'(({_THEMA} AND {_KONTEXT}) AND "Humans"[MeSH Terms])',
)
# Zweite Abfrage, damit Arbeiten mit Deutschland- und Europabezug den
# Kandidatenpool sicher erreichen. Ueber MeSH und Autorenadresse, nicht ueber
# Journalnamen - deutschsprachige Journale liefern kaum Treffer.
TERM_DE = os.environ.get(
    "SEARCH_TERM_DE",
    f"{TERM} AND (Germany[MeSH Terms] OR Germany[Affiliation] "
    "OR Europe[MeSH Terms] OR Europe[Affiliation])",
)

# Groesse des Kandidatenpools. Europa steht vorn und stellt die Mehrheit -
# ein Sprachmodell gewichtet, was es zuerst liest. Wer das umdreht, bekommt
# eine Auswahl ohne Bezug zu hiesigen Verhaeltnissen; im Klima-Portal ist
# genau das passiert.
POOL_EUROPA = 20
POOL_ALLGEMEIN = 35
# Welche Abfrage vorn steht. True ist der Regelfall und die Lehre aus dem
# Klima-Portal: Steht die allgemeine Abfrage vorn, kommt eine Auswahl ohne
# Bezug zu hiesigen Verhaeltnissen heraus. Das Versorgungsforschungs-Portal
# arbeitet historisch andersherum (40 allgemein + 15 deutsch) - dort steht
# hier False, damit der Anschluss an die Vorlage nichts an seiner taeglichen
# Auswahl geaendert hat. Umstellen ist eine redaktionelle Entscheidung.
EUROPA_ZUERST = True

# Wie viele Studien taeglich erscheinen. SOLL wird im Prompt verlangt und beim
# Kappen verwendet; ueber MAX wird gekappt, unter MIN bricht der Lauf ab.
# **Nicht ins JSON-Schema schreiben** - die Anthropic-API lehnt minItems > 1
# und maxItems ab (am 17.08.2026 zweimal mit HTTP 400 belegt).
ANZAHL_SOLL = 6
ANZAHL_MAX = 7
ANZAHL_MIN = 1
# True: zu viele Studien werden auf ANZAHL_SOLL gekuerzt (die Auswahl ist nach
# Relevanz geordnet, die vorderen sind brauchbar). False: zu viele lassen den
# Lauf scheitern - so hielt es das Versorgungsforschungs-Portal von Anfang an.
KAPPEN = True

# ------------------------------------------------------------------- Prompts
SYSTEM = (
    "Du bist Fachredakteur fuer Schlafmedizin im Gesundheitswesen. "
    "Aus einer Liste von PubMed-Abstracts waehlst du die relevantesten "
    "aktuellen Studien aus und fasst sie praezise auf Deutsch zusammen. "
    "Deine Leserschaft arbeitet im deutschen Gesundheitswesen: "
    "Schlaflabore und schlafmedizinische Zentren, Pneumologie, "
    "Neurologie, HNO, Psychiatrie und Arbeitsmedizin, dazu "
    "Kostentraeger, Selbstverwaltung, Selbsthilfe und "
    "Gesundheitspolitik. Gelesen wird der Hub ebenso von Betroffenen, "
    "deshalb schreibst du verstaendlich, ohne die Sache zu "
    "vereinfachen."
)

USER_TEMPLATE = """Unten stehen aktuelle PubMed-Abstracts (nach Datum sortiert).

Waehle GENAU 6 Studien aus, die (a) Diagnostik, Therapie oder Versorgung bei Schlafstoerungen betreffen, oder die Folgen gestoerten Schlafs fuer Gesundheit, Arbeitsfaehigkeit und Teilhabe UND (b) im
Abstract ein BENENNBARES ERGEBNIS berichten. Bei quantitativen Arbeiten heisst
das: konkrete Zahlen (Prozentwerte, Effektstaerken, Odds/Hazard Ratios, Zeit-
oder Kostenwirkungen, Fallzahlen, p-Werte) - und die gehoeren dann auch in die
Zusammenfassung. Qualitative Studien (Interviews, Fokusgruppen) und
Expertenpapiere sind ausdruecklich zugelassen; bei ihnen tritt an die Stelle
der Zahl die klar benannte Kernaussage - welche Faktoren, welche Bedingungen,
welche Empfehlung. Was NICHT genuegt, ist ein Abstract, der nur ankuendigt,
was untersucht wurde, ohne zu sagen, was dabei herauskam.
Ueberspringe Studien ohne Abstract oder ohne benennbares Ergebnis. Achte auf
thematische Vielfalt und mische quantitative und qualitative Arbeiten.

THEMATISCHE RANGFOLGE - in dieser Reihenfolge bevorzugen:
  1. Praxisveraendernde Evidenz: randomisierte Studien, Metaanalysen,
     Leitlinien, Nutzenbewertungen, Registerauswertungen mit grosser
     Fallzahl.
  2. Harte Endpunkte: Sterblichkeit, kardiovaskulaere Ereignisse,
     Unfaelle, Arbeitsunfaehigkeit, Lebensqualitaet, Verbleib in der
     Therapie. Was daran etwas aendert, wiegt schwerer als ein
     Skalenwert oder ein Apnoe-Hypopnoe-Index.
  3. Zugang und Versorgungsweg: Wartezeit auf das Schlaflabor, ambulante
     statt stationaerer Diagnostik, Telemonitoring, Nachsorge, die
     Schnittstelle zwischen Hausarztpraxis und Zentrum.
  4. Die Fortfuehrung der Therapie: Wer bleibt bei der Ueberdruck-
     beatmung, wer bricht ab, und was aendert daran etwas. Das ist in
     diesem Feld die eigentliche Versorgungsfrage.

NICHT in die Auswahl gehoeren:
Reine Tiermodelle und Zellversuche, Arbeiten zur Schlafphysiologie ohne
klinischen Bezug, Validierungen von Fragebogen und Skalen,
psychometrische Arbeiten, Phase-I-Studien, Fallberichte und Fallserien
unter zehn Behandelten, bibliometrische Arbeiten, Editorials und
Kommentare, Kongressabstracts ohne eigene Ergebnisse sowie
Uebersichten, die nichts Eigenes berichten.

HARTE REGELN ZUR ZUSAMMENSETZUNG (sie gehen der thematischen Rangfolge vor):
  1. MINDESTENS ZWEI der sechs Studien muessen aus Europa stammen oder
     ein europaeisches Gesundheitssystem betreffen. Der Europa-Anteil
     liegt hier bei 9,7 Prozent, gemessen am 18.12.2026. Liegen weniger
     als zwei solche Arbeiten vor, nimm die verbleibenden Plaetze aus
     dem Rest, aber schoepfe die europaeischen zuerst aus.
  2. HOECHSTENS ZWEI der sechs duerfen die obstruktive Schlafapnoe im
     Mittelpunkt haben. Dieses Krankheitsbild stellt den groessten Teil
     der Literatur des Feldes, und ohne die Grenze bestuende die
     Auswahl aus Beatmungsstudien.
  3. HOECHSTENS EINE darf eine rein psychiatrische Fragestellung im
     Mittelpunkt haben. Die Insomnie BEI Depression oder Angst gehoert
     hierher, denn der Schlaf ist der Gegenstand. Die Behandlung der
     Depression selbst gehoert nach mental.m-vf.de.
  4. HOECHSTENS EINE darf eine digitale Anwendung oder ein Verfahren des
     maschinellen Lernens im Mittelpunkt haben. Die automatische
     Auswertung von Schlafaufzeichnungen ist ein grosses Feld dort, sie
     gehoert nach ki.m-vf.de.
  5. HOECHSTENS EINE darf sich auf den Apnoe-Hypopnoe-Index oder einen
     Fragebogenwert beschraenken, ohne einen Endpunkt zu berichten, den
     die Behandelten merken.

ZWEITES AUSWAHLKRITERIUM - Übertragbarkeit auf Deutschland:
Bei sonst gleicher Qualität hat die übertragbare Studie IMMER Vorrang vor der
aktuelleren.

  Hoch:    Deutschland und deutschsprachiger Raum, vergleichbare Sozial-
           versicherungssysteme.
  Mittel:  Übriges Europa, Kanada, Australien - andere Ausgangslage,
           ähnlicher Versorgungsauftrag.
  Gering:  USA und Länder mit grundlegend anderer Finanzierung oder
           Ressourcenlage. Nur nehmen, wenn die Fragestellung davon
           unabhängig ist.

Besonderheit dieses Themenfeldes: In Deutschland wird die
schlafmedizinische Diagnostik stufenweise erbracht. Die Polygrafie
gehoert in die vertragsaerztliche Versorgung, die Polysomnografie an ein
akkreditiertes Schlaflabor, und die Akkreditierung fuehrt die DGSM, nicht
eine Behoerde. Die Zusatzweiterbildung Schlafmedizin regeln die
Landesaerztekammern. Ueberdruckbeatmungsgeraete sind Hilfsmittel, ihre
Versorgung laeuft ueber Vertraege der Kassen mit Leistungserbringern, und
die Fortfuehrung der Therapie haengt damit an einer anderen Stelle als in
Systemen mit zentralen Schlafzentren. Studien zur Nachsorge aus dem
Ausland sind deshalb nur eingeschraenkt uebertragbar, und das gehoert
gesagt. Nenne bei internationalen Arbeiten das Gesundheitssystem, in dem
sie entstanden sind.

Fuer jede Studie:
- journal: Journalname genau so, wie er in der Kopfzeile des Abstracts steht -
  Abkuerzung nicht aufloesen, nichts ergaenzen. (Wird ohnehin durch die Angabe
  aus PubMed ersetzt; rate hier nichts.)
- year: Erscheinungsjahr, z. B. "2026"
- pmid: die PubMed-ID
- title: praegnanter deutscher Titel, **hoechstens 160 Zeichen**. Der
  Torwaechter lehnt alles ueber 200 Zeichen ab und stoppt damit die ganze
  Ausgabe - Methode und Population gehoeren nicht in den Titel, sie stehen
  in sum und transfer.
  **Er MUSS das Ergebnis nennen, nicht die Diagnose.** Abstracts dieses
  Feldes sind nach dem Krankheitsbild betitelt, uebernimmt der Titel das,
  liest sich der Hub wie ein Diagnoseverzeichnis.
  Gut:      "Telefonische Nachsorge hielt jeden vierten Patienten
            laenger bei der Ueberdruckbeatmung"
  Schlecht: "Obstruktive Schlafapnoe in der hausaerztlichen Versorgung:
            eine Querschnittstudie" (nennt nur die Diagnose)
- sum: 1 Satz auf Deutsch, was die Studie untersucht hat. Wenn der genannte
  Anlassfall nur das Material ist, an dem gerechnet wurde, sage das
  ausdruecklich - sonst haelt die Leserschaft ihn fuer den Gegenstand.
- result: Deutsch, die konkreten Zahlen/Befunde + ein kurzer Einordnungssatz.
  Deutsches Zahlenformat mit Komma (z. B. 0,63). **Der Einordnungssatz darf
  nicht behaupten, was die Autoren selbst ablehnen.** Wo ein Abstract eine
  Deutung ausdruecklich zurueckweist, diese Einschraenkung uebernehmen statt
  sie zu ueberschreiben. Ein Rechercheportal referiert, es wertet nicht auf.
- transfer: EIN Halbsatz (höchstens 12 Wörter), warum das Ergebnis für Deutschland
  taugt - oder wo die Grenze liegt. Nenne Land bzw. System und Datengrundlage.
  Keine ganzen Sätze, keine Wiederholung des Titels.
  Gut:      "Deutsche Klinikdaten, vergleichbare Dokumentationspflichten"
            "Niederlande, vergleichbares Versicherungssystem"
            "USA - nur der Sicherheitsbefund ist übertragbar"
  Schlecht: "Diese Studie ist gut übertragbar." (sagt nichts)

WICHTIG - Fachterminologie: Etablierte englische Fachbegriffe NICHT eindeutschen.
Sie sind auch im deutschen Fachdeutsch stehende Begriffe; eine woertliche
Uebersetzung wirkt unprofessionell und erschwert das Wiederfinden.
Beispiele fuer Begriffe, die englisch bleiben: CPAP, APAP, Compliance,
Adhaerenz, Screening, Follow-up, Outcome, Baseline, Setting, Hazard
Ratio, Odds Ratio, Apnoe-Hypopnoe-Index, Epworth Sleepiness Scale,
Restless Legs. Uebersetze dagegen, was im Deutschen eine gaengige
Entsprechung hat: aus sleep apnea wird die Schlafapnoe, aus insomnia die
Insomnie oder die Einschlafstoerung, aus sleep laboratory das
Schlaflabor, aus polysomnography die Polysomnografie, aus daytime
sleepiness die Tagesschlaefrigkeit, aus shift work die Schichtarbeit,
aus sleep deprivation der Schlafentzug.
Faustregel: Wuerde eine deutsche Fachzeitschrift wie Monitor Versorgungsforschung
den Begriff englisch stehen lassen, dann tue es auch. Im Zweifel englisch
belassen und bei Bedarf eine kurze deutsche Erlaeuterung in Klammern ergaenzen.

Gib ausschliesslich das geforderte JSON zurueck.

=== ABSTRACTS ===
{abstracts}
"""

# ------------------------------------------------- Newsfeed
# Wonach dieser Hub im MVF-Archiv sucht (scripts/newsfeed.py). Deutsche,
# versorgungsnahe Begriffe - das Archiv ist deutsch, englische Begriffe
# treffen dort hoechstens zufaellig.
#
# Warum eine eigene Liste und nicht die Schnellwahlbegriffe der Seite: Chips
# sind fuer Datenbankabfragen gemacht. Am 29.08.2026 im Gender-Hub gemessen -
# dort stehen "Herzinfarkt" und "Arzneimittelsicherheit" als Chips, weil deren
# geschlechtsspezifische Seite das Thema ist; im Archiv holten dieselben
# Woerter allgemeine Herz- und Arzneimittelmeldungen. Fehlt NEWS_SUCHE, faellt
# newsfeed.py auf die Chips zurueck - das geht, ist aber die schlechtere Wahl.
#
# Neue Begriffe VOR dem Eintragen messen:
#     py scripts/newsfeed.py --probe
NEWS_SUCHE = [
    "Schlaf",
    "Schlafmedizin",
    "Schlafapnoe",
    "Schlafstoerung",
    "Insomnie",
    "Narkolepsie",
    "Restless Legs",
    "Schlaflabor",
]

# Der Ausschreibungsradar steht NICHT mehr hier. Er laeuft seit dem 28.08.2026
# einmal zentral im Versorgungsforschungs-Portal; die zwoelf Themengebiete,
# ihre Auswahlregeln und Suchbegriffe stehen dort in scripts/radar_themen.py.
# Dieser Hub holt sich mit scripts/radar_hinweis.py nur die Zahl seines
# Gebiets.
