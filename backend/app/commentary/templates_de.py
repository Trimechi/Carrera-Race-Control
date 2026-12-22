"""German commentary templates: event key -> variants (same coverage as templates_en).

Nicknames and spoken numbers are inserted unchanged, so the sentences avoid everything that
would need inflection: no genitive of a name, no gendered pronoun for a driver, and times stand
on their own ("Rundenzeit: ...") instead of after a preposition.
"""

LANGUAGE_NAME = "German"

TEMPLATES: dict[str, list[str]] = {
    "race_started": [
        "Grünes Licht! Das Rennen läuft!",
        "Und los geht's! Die Motoren heulen auf!",
        "Die Ampel ist aus, auf geht die wilde Jagd!",
        "Start frei! Der Kampf beginnt!",
    ],
    "lap_completed": [
        "{name} beendet die Runde: {lap_time}.",
        "Runde {lap} für {name}, {lap_time}.",
        "{name} fährt über die Linie: {lap_time}.",
        "Wieder eine Runde für {name}, {lap_time}.",
    ],
    "leader_lap": [
        "{name} führt das Rennen an, Runde {lap}, {lap_time}.",
        "{name} liegt vorn, letzte Runde: {lap_time}.",
        "{name} führt das Feld an und hat Runde {lap} geschafft.",
        "{name} verteidigt die Führung, Rundenzeit: {lap_time}.",
    ],
    "final_lap": [
        "Letzte Runde! {name} liegt vorn!",
        "Die letzte Runde läuft, {name} führt das Feld an!",
        "Noch eine Runde, jetzt entscheidet sich alles! {name} ist vorn.",
    ],
    "best_lap_overall": [
        "Schnellste Runde des Rennens für {name}: {lap_time}!",
        "{name} setzt die Bestmarke: {lap_time}!",
        "Was für eine Runde von {name}! {lap_time}, Bestzeit im Rennen!",
        "Niemand war schneller als {name}: {lap_time}!",
    ],
    "best_lap_personal": [
        "{name} verbessert die eigene Bestzeit: {lap_time}.",
        "Die bisher beste Runde für {name}, {lap_time}.",
        "Persönliche Bestzeit für {name}: {lap_time}.",
    ],
    "sector_best": [
        "Bestzeit für {name} in Sektor {sector}!",
        "Schnellster Sektor {sector} im ganzen Rennen: {name}!",
        "{name} fliegt durch Sektor {sector}, das ist Bestzeit!",
        "Niemand war in Sektor {sector} schneller als {name}!",
    ],
    "sector_personal": [
        "{name} wird schneller in Sektor {sector}.",
        "Persönliche Bestzeit für {name} in Sektor {sector}.",
        "{name} legt in Sektor {sector} noch etwas zu.",
    ],
    "track_record": [
        "Neuer Streckenrekord! {name}: {lap_time}! Vorher hielt ihn {holder}, {previous_time}.",
        "Der Streckenrekord ist gefallen! {name}: {lap_time}, bisher {holder}: {previous_time}.",
        "Geschichte auf dieser Strecke! Neuer Rekord für {name}: {lap_time}!",
        "Streckenrekord für {name}: {lap_time}! Hier war noch nie jemand schneller.",
        "{name} trägt sich ins Rekordbuch ein: {lap_time}!",
    ],
    "position_change": [
        "{name} zieht an {passed} vorbei auf Platz {position}!",
        "Überholmanöver! {name} schnappt sich {passed}!",
        "{name} nimmt {passed} Platz {position} ab!",
        "{name} macht einen Platz gut, jetzt Platz {position}!",
        "Was für ein Manöver! {name} fährt vor auf Platz {position}.",
    ],
    "pit_entry": [
        "{name} biegt in die Box ab.",
        "Boxenstopp für {name}.",
        "{name} fährt in die Boxengasse.",
    ],
    "pit_exit": [
        "{name} kommt aus der Box zurück.",
        "{name} verlässt die Box und ist wieder auf der Strecke!",
        "Frisch getankt, {name} fährt weiter mit Tankstand {fuel}.",
        "{name} ist wieder im Rennen.",
    ],
    "low_fuel": [
        "Achtung, bei {name} ist der Tank fast leer!",
        "{name} hat nur noch wenig Sprit, Tankstand {fuel}.",
        "{name} fährt auf Reserve, Zeit für einen Boxenstopp?",
    ],
    "race_finished": [
        "Die Zielflagge fällt! {winner} gewinnt!",
        "Es ist vorbei! {winner} holt den Sieg!",
        "Großer Sieg für {winner}, Platz zwei geht an {second}!",
        "Das Rennen ist entschieden, {winner} steht ganz oben!",
    ],
    "driver_assigned": [
        "{name} übernimmt Auto {car}.",
        "{name} sitzt am Steuer von Auto {car}.",
        "Auto {car} geht an {name}.",
    ],
    "car_paired": [
        "{name} ist bereit an Regler {controller}.",
        "Regler {controller} ist mit {name} verbunden.",
        "{name} hört auf Regler {controller}.",
    ],
    "idle": [
        "Ruhe auf der Strecke, wer ist bereit für das nächste Rennen?",
        "Alles still hier, die Motoren warten.",
        "Niemand auf der Strecke, wer traut sich?",
    ],
    # ---- event mode: false start (by action; with / without the car) and session end
    "false_start_warn": [
        "Fehlstart! {name} ist zu früh losgefahren!",
        "{name} war zu schnell am Regler, das ist ein Fehlstart!",
        "Zu ungeduldig, {name}! Fehlstart!",
    ],
    "false_start_anon": [
        "Fehlstart! Da war jemand zu früh dran!",
        "Zu früh! Der Start wird abgebrochen!",
        "Ein Fehlstart, alle zurück an die Linie!",
    ],
    "false_start_penalty": [
        "Fehlstart von {name}: {penalty} Strafe!",
        "{name} fährt zu früh los, das kostet {penalty}!",
        "Teurer Fehler von {name}: Fehlstart, {penalty} Zeitstrafe!",
    ],
    "false_start_restart": [
        "Fehlstart von {name}! Wir starten noch einmal!",
        "{name} ist zu früh losgefahren, der Start wird wiederholt!",
        "Zu früh, {name}! Zurück an die Linie, neuer Start!",
    ],
    "false_start_restart_anon": [
        "Fehlstart! Der Start wird wiederholt!",
        "Zu früh! Zurück an die Linie, wir starten noch einmal!",
        "Start abgebrochen, die Ampel geht gleich wieder an!",
    ],
    "session_finished": [
        "{session} ist vorbei: {winner} gewinnt!",
        "Die Zielflagge fällt! {winner} siegt, Platz zwei für {second}!",
        "Feierabend auf der Strecke, der Sieg geht an {winner}!",
        "Das war's! {winner} holt den Sieg!",
    ],
    "practice_finished": [
        "{session} ist vorbei, {winner} steht ganz oben auf der Zeitenliste!",
        "Ende des Trainings: {winner} war am schnellsten!",
        "Das Training ist beendet, {winner} gibt das Tempo vor!",
    ],
    "qualifying_finished": [
        "Das Qualifying ist vorbei: Pole-Position für {winner}!",
        "{winner} holt die Pole! {second} startet direkt daneben!",
        "Die Pole-Position geht an {winner}!",
        "{session} ist vorbei, {winner} startet von ganz vorn!",
    ],
    # ---- incidents: a car is off the track (a variant with {sector} needs the Check Lanes)
    "incident_started": [
        "{name} ist abgeflogen! Ein Streckenposten bitte!",
        "Ärger für {name}, das Auto steht auf der Strecke!",
        "{name} ist raus, gelbe Flagge!",
        "Vorsicht! Abflug von {name} in Sektor {sector}!",
        "Gelbe Flagge in Sektor {sector}, {name} ist abgeflogen!",
    ],
    "incident_again": [
        "{name} ist schon wieder abgeflogen, Abflug Nummer {count}!",
        "Und wieder {name}! Abflug Nummer {count}!",
        "Noch ein Abflug von {name}, das ist Nummer {count}!",
        "Abflug Nummer {count}, diesmal in Sektor {sector}: {name} ist wieder raus!",
    ],
    "incident_cleared": [
        "{name} ist wieder auf der Strecke!",
        "Und {name} fährt wieder!",
        "{name} ist zurück im Rennen.",
        "Weiter geht's, {name} ist wieder dabei!",
    ],
    "pit_missed": [
        "{name} hat den Pflichtstopp ausgelassen, {penalty} Strafe!",
        "Kein Pflichtstopp von {name}, das kostet {penalty}!",
        "{name} hat zu wenig Boxenstopps gemacht, Zeitstrafe: {penalty}.",
    ],
    "fuel_strategy": [
        "{name} muss spätestens in Runde {lap} an die Box, der Sprit reicht nicht.",
        "Strategiefrage für {name}: Ein Stopp ist fällig bis Runde {lap}.",
        "{name} kommt ohne Tanken nicht ins Ziel, Boxenstopp bis Runde {lap}.",
    ],
    # ---- pace car, and the invented weather before a race (switchable in the settings)
    "pace_car_out": [
        "Das Pace Car kommt raus! Kurz durchatmen, das Rennen wird angehalten, bis sich alles "
        "sortiert hat!",
        "Pace Car auf der Strecke! Jetzt heißt es Tempo raus und Plätze halten, gleich geht "
        "der Kampf weiter!",
        "Was für ein Durcheinander! Das Pace Car übernimmt und bringt wieder Ordnung ins Feld!",
        "Alle mal langsam! Das Rennen macht eine kurze Pause, damit sich das Feld neu "
        "sortieren kann!",
    ],
    "pace_car_in": [
        "Das Pace Car biegt in die Box ab! Das Rennen ist wieder frei, Vollgas!",
        "Und weiter geht's! Das Pace Car ist weg, jetzt wird wieder richtig gefahren!",
        "Freie Fahrt! Das Pace Car verschwindet in der Box, und das Feld stürmt wieder los!",
        "Alles sortiert, das Pace Car ist drin! Jetzt geht die Jagd weiter!",
    ],
    "weather_sunny": [
        "Traumwetter an der Strecke! Die Sonne lacht bei {air} Grad, der Asphalt hat {track} "
        "Grad, und der Grip ist perfekt!",
        "Strahlend blauer Himmel, {air} Grad! Die Strecke ist trocken und {track} Grad warm, "
        "das riecht nach schnellen Runden!",
        "Kaiserwetter zum Rennen! {air} Grad in der Luft, {track} Grad auf der Strecke, "
        "besser geht es nicht!",
    ],
    "weather_hot": [
        "Was für eine Hitze! {air} Grad im Schatten, {track} Grad auf dem Asphalt, da kochen "
        "die Reifen!",
        "Hier brennt die Sonne! Bei {air} Grad glüht die Strecke mit {track} Grad, das wird "
        "eine echte Hitzeschlacht!",
        "Puh, {air} Grad! Der Asphalt ist {track} Grad heiß, jetzt sind Reifen und Nerven gefragt!",
    ],
    "weather_cloudy": [
        "Dichte Wolken über der Strecke, aber es bleibt trocken! {air} Grad Luft, {track} "
        "Grad Asphalt, beste Bedingungen für harte Zweikämpfe!",
        "Grauer Himmel, {air} Grad, und die Strecke ist trocken! Bei {track} Grad Asphalt "
        "halten die Reifen ewig!",
        "Die Sonne macht heute Pause, wir nicht! {air} Grad, trockene Strecke mit {track} "
        "Grad, es ist angerichtet!",
    ],
    "weather_rain": [
        "Es regnet! Bei {air} Grad steht das Wasser auf der Strecke, das wird die reinste "
        "Rutschpartie!",
        "Regen über der Strecke, {air} Grad! Der Asphalt glänzt, der Grip ist weg, jetzt "
        "zählt Gefühl am Regler!",
        "Nasse Strecke, {air} Grad, und dunkle Wolken ziehen auf! Wer hier zu früh Gas gibt, "
        "fliegt ab!",
    ],
    "weather_fog": [
        "Nebel liegt über der Strecke! {air} Grad, feuchter Asphalt, und die nächste Kurve "
        "ist kaum zu sehen!",
        "Man sieht die Hand vor Augen nicht! Dichter Nebel bei {air} Grad, das wird ein Blindflug!",
        "Geheimnisvolle Stimmung an der Strecke! Nebelschwaden, {air} Grad, und die Fahrbahn "
        "ist tückisch feucht!",
    ],
    "weather_cold": [
        "Eiskalt hier an der Strecke! Nur {air} Grad, der Asphalt hat {track} Grad, da "
        "brauchen die Reifen ein paar Runden!",
        "Mütze auf, Motoren an! {air} Grad und kalter Asphalt, in den ersten Kurven wird es "
        "richtig glatt!",
        "Frostige Bedingungen! {air} Grad in der Luft, {track} Grad auf der Strecke, wer "
        "bringt zuerst Wärme in die Reifen?",
    ],
}

# Placeholders that never carry changing numbers: variants using only these may be cached.
STATIC_FIELDS = frozenset(
    {"name", "winner", "second", "passed", "holder", "sector", "car", "session"}
)
