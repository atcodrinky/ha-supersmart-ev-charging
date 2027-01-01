# SuperSmart EV Charging per Home Assistant

[![HACS Custom](https://img.shields.io/badge/HACS-Custom-orange.svg)](https://www.hacs.xyz/)
[![Home Assistant](https://img.shields.io/badge/Home%20Assistant-2024.1%2B-blue.svg)](https://www.home-assistant.io/)

🇮🇹 Italiano · [🇬🇧 English](README.en.md)

SuperSmart EV Charging riunisce in un'unica integrazione Home Assistant la
gestione della ricarica da surplus fotovoltaico, la ricarica notturna, il
bilanciamento dinamico dei carichi e i comandi manuali della wallbox.

Nasce dalla logica delle automazioni per **Skoda Elroq/Enyaq e Silla Prism**, ma
può essere configurata per altri veicoli e wallbox che espongono entità e
comandi equivalenti.

> [!WARNING]
> Disattiva le vecchie automazioni EV prima di attivare l'integrazione: due
> controller contemporanei potrebbero inviare comandi concorrenti alla wallbox.

## Funzionalità

| Funzione | Descrizione |
|---|---|
| ☀️ **Surplus FV** | Modula la corrente usando l'energia solare disponibile e un offset di rete configurabile |
| 🌙 **Ricarica notturna** | Carica soltanto nella fascia off-peak scelta, per esempio F3, fino al target SOC utente |
| ⚡ **Load balancing** | Limita la ricarica in base alla soglia operativa totale e ai consumi dell'abitazione |
| 🔋 **Doppio target SOC** | Target utente per la notte e target veicolo per FV e Forza Ricarica |
| 🚀 **Forza Ricarica** | Avvia la ricarica indipendentemente da fascia tariffaria e surplus FV |
| 🗓️ **Partenza programmata** | Calcola l'ultimo avvio utile per raggiungere il target veicolo entro l'orario scelto |
| 🛑 **Master Stop** | Revoca immediatamente l'autorizzazione e blocca ogni modalità di ricarica |
| 🔄 **Sincronizzazione SOC** | Sincronizza il target veicolo con il limite di carica dell'auto, se configurato |
| ⏱️ **Stime di ricarica** | Calcola tempo rimanente e ora di fine usando SOC, capacità utile e potenza reale |
| 📱 **Live Activity / Live Update** | Mostra SOC, target, modalità e ora di fine stimata sulla schermata di blocco |
| 📡 **MQTT configurabile** | Topic, payload e telemetria configurabili; autorizzazione e revoca possono usare button HA |
| 🛡️ **Protezioni operative** | Ingressi validati, isteresi FV, corrente minima, limiti massimi e anti-spam dei comandi |

## Compatibilità e requisiti

### Requisiti

- Home Assistant 2024.1 o successivo;
- HACS per l'installazione come repository personalizzato;
- un sensore del SOC del veicolo;
- sensori di potenza rete, produzione FV, stato e potenza wallbox;
- MQTT configurato in Home Assistant se si desidera il controllo automatico
  della modalità e della corrente della wallbox.

Le Live Activity richiedono Home Assistant Core 2026.7 o successivo, iOS 17.2
o successivo e Home Assistant Companion App per iOS 2026.7.0 o successiva. Le
prime build 2026.7 erano distribuite tramite TestFlight: è consigliato usare la
versione più recente disponibile e abilitare Live Activities nelle impostazioni
della Companion App. Su Android 16 o successivo vengono mostrate come Live
Update; sui dispositivi Android precedenti resta disponibile la notifica con
avanzamento.

### Convenzioni richieste

- La potenza di rete deve essere **positiva in import** e **negativa in export**.
- Le potenze devono essere espresse in Watt.
- Lo stato wallbox deve esporre i valori `idle`, `waiting`, `pause` e
  `charging`.
- Per wallbox diverse da Silla Prism occorrono topic e payload equivalenti a
  quelli richiesti dalla configurazione MQTT.
- Un ingresso critico `unknown` o `unavailable` sospende l'invio di nuovi
  comandi fino al ritorno di dati validi.

## Installazione via HACS

1. Apri **HACS → Integrazioni**.
2. Dal menu ⋮ scegli **Repository personalizzati**.
3. Inserisci
   `https://github.com/atcodrinky/ha-supersmart-ev-charging` e seleziona la
   categoria **Integrazione**.
4. Installa SuperSmart EV Charging e riavvia Home Assistant.
5. Vai in **Impostazioni → Dispositivi e servizi → Aggiungi integrazione** e
   cerca **SuperSmart EV Charging**.

## Configurazione guidata

### Passaggio 1 — Parametri generali

| Campo | Descrizione | Valore iniziale |
|---|---|---|
| Nome istanza e dispositivo | Nome dell'auto usato anche come base per gli ID entità | SuperSmart EV Charging |
| Limite operativo potenza totale | Tetto complessivo desiderato per casa e wallbox | 5700 W |
| Capacità utile batteria | Capacità realmente utilizzabile, modificabile nel tempo | 60 kWh |
| Target SOC utente | Obiettivo notturno e valore ripristinato alla disconnessione | 50% |
| Target SOC veicolo | Obiettivo usato da FV e Forza Ricarica | 80% |
| Ricarica senza SOC | Continua il controllo affidando lo stop al target dell'auto | Disattivata |
| Fascia off-peak | Abilita la logica della ricarica notturna | Attiva |
| MQTT | Abilita il controllo della wallbox tramite MQTT | Attivo |
| Telemetria energia MQTT | Pubblica i dati energetici sui topic configurati | Attiva |
| Notifiche | Apre la configurazione facoltativa delle notifiche | Disattivate |
| Live Activity / Live Update | Apre la configurazione facoltativa per i telefoni Companion App | Disattivata |

### Passaggio 2 — Entità Home Assistant

#### Entità obbligatorie

| Ruolo | Requisito | Esempio |
|---|---|---|
| SOC veicolo | Percentuale numerica | `sensor.elroq_percentuale_batteria` |
| Potenza rete | W, positivo import e negativo export | `sensor.rete_power` |
| Produzione FV | Potenza in W | `sensor.fotovoltaico_power` |
| Stato wallbox | `idle`, `waiting`, `pause`, `charging` | `sensor.silla_prism_stato_wallbox` |
| Potenza wallbox | Potenza in W; il segno viene ignorato | `sensor.wallbox_potenza` |
| Fascia tariffaria | Necessaria solo se la fascia off-peak è attiva | `sensor.pun_fascia_corrente` |

#### Entità opzionali

| Ruolo | Comportamento se non configurato |
|---|---|
| Veicolo collegato | Derivato dallo stato wallbox: `idle` indica scollegato |
| Limite di carica veicolo | Il target interno resta utilizzabile, senza sincronizzazione con l'auto |
| Potenza istantanea totale | Calcolata come potenza rete + produzione FV |
| Tensione wallbox | Usa 230 V; i valori letti sono limitati internamente a 180–260 V |
| Modalità/porta wallbox | Usata soltanto per migliorare la classificazione delle notifiche |
| Button autorizza/revoca | Usa come fallback i topic MQTT configurati |

Se la fascia off-peak è attiva, seleziona anche il sensore tariffario e indica il
valore che identifica la fascia economica, per esempio `F3`.

### Modificare le entità dopo la configurazione

Tutte le entità sorgente scelte nel Passaggio 2 possono essere sostituite in
seguito da **Impostazioni → Dispositivi e servizi → SuperSmart EV Charging →
Configura → Entità e sensori**. È utile, per esempio, quando un'integrazione
del veicolo viene sostituita e assegna nuovi ID alle sue entità.

Si consiglia di effettuare il cambio a ricarica ferma. Le modifiche rimangono in
bozza fino alla pressione di **Salva ed esci**: Home Assistant ricarica soltanto
l'istanza interessata, senza richiedere un riavvio completo. Il dispositivo, le
entità create da SuperSmart e il relativo storico non vengono ricreati.

### Passaggio facoltativo — Notifiche

Se abilitate nel primo passaggio, è possibile scegliere da un menu uno o più
servizi `notify.*`, usare automaticamente la lingua di Home Assistant oppure
selezionare italiano o inglese. Titoli e messaggi possono essere personalizzati
con `{mode}`, `{soc}`, `{target}`, `{time_remaining}` e `{charge_end_time}`.
La variabile `{instance}` identifica l'auto e compare nei titoli predefiniti.

Le notifiche possono anche essere abilitate, disabilitate o modificate in
seguito dall'icona dell'ingranaggio dell'integrazione. La stessa pagina mostra
direttamente attivazione, destinatari e lingua; abilitando la personalizzazione,
il passaggio successivo permette di modificare titoli e messaggi. Non è
necessario ricreare il dispositivo o le entità.

### Passaggio facoltativo — Live Activity / Live Update

La sessione di ricarica può essere mostrata sulla schermata di blocco e, sui
modelli iPhone compatibili, nella Dynamic Island. Il titolo parte dal nome
dell'istanza ma è modificabile separatamente, per esempio `Škoda Elroq`,
`Tesla Model 3` o `Auto di Marco`.

È possibile scegliere uno o più servizi diretti `notify.mobile_app_*`, il nome
mostrato, la modalità degli aggiornamenti e un collegamento facoltativo alla
plancia. Con **Avanzamento SOC** la barra viene aggiornata secondo una soglia
dall'1% al 25% (predefinita 5%); con **Solo eventi importanti** non vengono
inviate push intermedie e la Live Activity viene aggiornata soltanto all'avvio
e alla conclusione o arresto della ricarica. Sono accettati percorsi relativi come
`/lovelace/auto` e indirizzi HTTPS completi. Un tocco sulla Live Activity apre
direttamente quella pagina.

In modalità Avanzamento SOC gli aggiornamenti intermedi sono silenziosi e usano
la stessa attività. La vista
compatta mostra il SOC con icona batteria, una barra percentuale, la modalità,
il target attivo e l'ora di fine stimata su due righe. I testi predefiniti sono
`☀️ FV`, `🌙 F3` e `💪 MAX`. Il target è quello utente in F3 e
quello veicolo in Solare e Forza. Se il SOC o la stima non sono disponibili,
l'integrazione omette soltanto il dato mancante.

Alla conclusione viene mostrato il SOC finale e il motivo dell'arresto. Dalla
configurazione iniziale o dalle opzioni si può scegliere se mantenere la Live
Activity fino alla rimozione manuale, chiuderla immediatamente oppure cancellarla
automaticamente dopo un intervallo da 1 a 480 minuti, predefinito a 60 minuti.

Dalle opzioni Live Activity si possono inoltre personalizzare tutti i messaggi
di ricarica e arresto, le emoji, gli a capo e il testo SOC in alto a destra.
Sono disponibili le variabili `{instance}`, `{mode}`, `{soc}`, `{target}`,
`{charge_end_time}` e `{reason}`. I campi non personalizzati continuano a usare
i valori predefiniti localizzati in italiano o inglese.

Apple consente a una Live Activity di restare attiva per un massimo di 8 ore.
Scaduto questo limite viene rimossa subito dalla Dynamic Island, ma può rimanere
sulla schermata di blocco per altre 4 ore: il tempo massimo visibile è quindi
12 ore. Questo limite riguarda solo la visualizzazione su iPhone e non interrompe
la ricarica né il funzionamento dell'integrazione.

Per modificare una configurazione esistente apri l'ingranaggio
dell'integrazione. Le pagine aggiornano una bozza: scegli **✅ Salva ed esci**
per memorizzare tutte le modifiche e ricaricare una sola volta l'istanza. La X
chiude il flusso senza applicare la bozza.

Nelle impostazioni generali puoi anche scegliere il target SOC utente
predefinito. Quando la wallbox torna in `idle` per la disconnessione del veicolo,
il target utente viene ripristinato automaticamente a quel valore.

Puoi inoltre attivare **Consenti la ricarica quando il SOC non è disponibile**,
anche in seguito dalle opzioni. È disattivata per impostazione predefinita. Se
abilitata, in caso di indisponibilità temporanea dell'integrazione del veicolo
SuperSmart continua ad avviare e modulare la wallbox secondo le regole FV, F3 e
Forza, ma affida lo stop finale al limite già memorizzato nell'auto. Finché il
SOC manca, il target utente F3 non può essere verificato, le stime mostrano
`N/A`, la Live Activity indica `SOC N/A` e non vengono generati falsi eventi di
target raggiunto. Master Stop e protezioni elettriche rimangono sempre attivi.

### Passaggio facoltativo — Partenza programmata

La modalità **Partenza programmata** rende l'auto pronta al target veicolo entro
una data e ora scelte. Puoi impostare manualmente l'entità **Auto pronta entro**
oppure aggiornarla da un'automazione, per esempio leggendo un turno dal
calendario. Lo switch omonimo abilita o sospende il piano senza cancellare la
scadenza.

L'integrazione calcola energia necessaria, rendimento e margine di sicurezza.
Prima dell'ultimo orario utile continua a sfruttare FV e F3; da quel momento
bypassa le preferenze tariffarie e carica con bilanciamento dinamico fino al
target veicolo. Restano prioritari Master Stop, protezioni elettriche e Forza
Ricarica. Margine, rendimento stimato e notifiche facoltative se il target è a
rischio sono modificabili con **Salva ed esci**, senza riavviare Home Assistant.

L'opzione **Massimizza F3 fino al target veicolo**, attiva per impostazione
predefinita, rende il piano consapevole della tariffa: durante F3 usa il target
veicolo invece del normale target utente notturno. Alla fine della fascia, se
il target non è ancora raggiunto, interrompe la sessione e attende l'avvio
programmato; se l'ultimo orario utile è già arrivato, passa direttamente alla
modalità Partenza programmata senza interrompere la ricarica. Disattivando
l'opzione viene mantenuto il comportamento tradizionale basato sul target
utente F3.

Se Home Assistant o l'integrazione vengono ricaricati mentre la wallbox sta già
caricando in modalità Solar, lo stato della porta viene usato per ripristinare
automaticamente la sessione FV interna. Target SOC attivo, tempo rimanente,
fine stimata, notifiche e Live Activity restano così allineati al target
veicolo.

Per evitare che l'orario stimato oscilli a ogni variazione dei consumi,
l'integrazione usa la media dei carichi domestici degli ultimi **5 minuti**.
Un avvio più tardivo richiede **5 minuti** di condizioni migliori stabili.
In modalità **Ricarica per la partenza**, la corrente viene ricalcolata in base
all'energia mancante e al tempo fino alla scadenza meno il margine di sicurezza.
Il limite istantaneo della casa ha priorità. Sotto 6 A la ricarica si sospende
e riparte con almeno 7 A disponibili. A 6 A può terminare in anticipo.
La ricarica F3 anticipata segue il suo limite notturno.

In **Opzioni → Partenza programmata** puoi attivare il reset allo scollegamento
(predefinito disattivato). Quando la wallbox passa da collegata a `idle` con
un piano abilitato e una scadenza impostata, vengono cancellate scadenza e
bozza e spento lo switch del piano. Il target veicolo torna all'80% anche
se prima era inferiore. Con un'entità limite configurata, l'integrazione richiede la
modifica anche all'auto se il limite è leggibile e l'auto è ancora scollegata.
La conferma di una nuova bozza riattiva il piano.

Dopo un riavvio di Home Assistant, un SOC temporaneamente non disponibile non
fa partire immediatamente un piano ancora in attesa: l'integrazione conserva
l'ultimo avvio stimato. Riprende subito soltanto una sessione programmata già
iniziata; se non esiste ancora una stima, usa la scadenza come ultimo limite e
nel frattempo continua ad applicare le normali regole FV, F3 e Forza.

Per l’uso manuale in plancia è disponibile anche **Auto pronta entro – bozza**:
le modifiche al selettore non influenzano la ricarica finché non viene premuto
**Conferma e attiva partenza**. La conferma abilita automaticamente anche lo
switch **Partenza programmata**. Il pulsante **Annulla modifica partenza** ripristina
nella bozza la scadenza attiva. Automazioni e calendari possono continuare a
scrivere direttamente sull’entità **Auto pronta entro**.

#### Esempio card mobile

L’esempio seguente permette di modificare la bozza e applicarla soltanto dopo
una conferma esplicita. Sostituisci gli entity ID con quelli effettivamente
creati per la tua istanza, visibili in **Impostazioni → Dispositivi e servizi →
Entità**.

```yaml
type: entities
title: Partenza programmata
show_header_toggle: false
entities:
  - entity: datetime.garage_supersmart_ev_charging_auto_pronta_entro_bozza
    name: Auto pronta entro
    icon: mdi:calendar-clock

  - type: button
    name: Applica programmazione
    icon: mdi:calendar-check
    action_name: Conferma e attiva
    tap_action:
      action: perform-action
      perform_action: button.press
      target:
        entity_id: button.garage_supersmart_ev_charging_conferma_auto_pronta_entro
      confirmation:
        title: Conferma partenza
        text: Applicare la data e l’ora selezionate?
        confirm_text: Applica
        dismiss_text: Annulla

  - type: button
    name: Ripristina valore attivo
    icon: mdi:undo
    action_name: Annulla
    tap_action:
      action: perform-action
      perform_action: button.press
      target:
        entity_id: button.garage_supersmart_ev_charging_annulla_modifica_partenza
```

Il selettore modifica esclusivamente la bozza. Il piano viene attivato e
ricalcolato solo premendo **Conferma e attiva**; **Annulla** ricarica nella
bozza l’ultima scadenza effettivamente applicata.

### Passaggio finale — Comandi MQTT

Il passaggio compare quando MQTT è abilitato.

| Funzione | Valore predefinito |
|---|---|
| Topic autorizza | `wallbox/command/authorize` |
| Topic revoca | `wallbox/command/revoke` |
| Topic limite corrente | `prism/1/command/set_current_limit` |
| Topic modalità | `prism/1/command/set_mode` |
| Payload Solare / Normale / Pausa | `1` / `2` / `3` |
| Telemetria rete | `prism/energy_data/power_grid` |
| Telemetria FV | `prism/energy_data/power_solar` |
| Telemetria casa | `prism/energy_data/power_house` |

Per Silla Prism è consigliato selezionare i button Home Assistant di
autorizzazione e revoca. I relativi topic MQTT sono pensati come fallback o per
wallbox differenti.

## Cosa crea in Home Assistant

L'integrazione appare nella scheda **Integrazioni** e crea un dispositivo
SuperSmart EV Charging con tutte le entità collegate. Non è necessario creare
manualmente helper `input_boolean`, `input_number`, `input_select` o
`input_datetime`.

I nomi visualizzati vengono tradotti nella lingua del backend Home Assistant al
momento della prima creazione. Il nome dell'istanza viene usato come base per
gli entity ID: `SuperSmart Elroq Charging` genera normalmente ID con prefisso
`supersmart_elroq_charging_`. Gli ID possono comunque variare: verifica quelli
effettivi in **Impostazioni → Dispositivi e servizi → Entità**.

### Più auto e wallbox

È possibile aggiungere più istanze dell'integrazione. Per distinguerle usa lo
schema **SuperSmart NOME_AUTO Charging**, per esempio `SuperSmart Elroq Charging`
e `SuperSmart Enyaq Charging`. Ogni istanza crea un dispositivo, entità, stato
persistente e logica di controllo separati.

Il sensore SOC del veicolo e il sensore di stato della wallbox non possono essere
riutilizzati in un'altra istanza: due controller sulla stessa auto o wallbox
invierebbero comandi concorrenti. Sensori comuni come rete, fotovoltaico e fascia
tariffaria possono invece essere condivisi.

Home Assistant conserva gli entity ID già registrati: l'aggiornamento non
rinomina quelli dell'istanza esistente. Il nuovo schema di nome viene applicato
automaticamente alle istanze create dalla v1.2.0 in poi.

### Sensori

| Sensore | Descrizione |
|---|---|
| Modalità ricarica | `idle`, `pv_surplus`, `night`, `force`, `scheduled_departure` o `master_stop` |
| Surplus FV | Margine FV già corretto con l'offset import/export configurato |
| Target SOC attivo | Target veicolo in FV/Forza, target utente nella ricarica notturna |
| Tempo ricarica rimanente | Durata stimata alla potenza istantanea |
| Fine ricarica stimata | Timestamp con fuso orario, formattato da Home Assistant |
| Corrente target wallbox | Ultimo limite di corrente effettivamente inviato |
| Corrente effettiva wallbox | Stima ottenuta da potenza wallbox e tensione |
| Ultimo motivo arresto | Target raggiunto, Master Stop, margine insufficiente, fine surplus o stop della wallbox |
| Stato dati veicolo | Disponibilità del SOC e stato dell'eventuale controllo affidato all'auto |
| Stato partenza programmata | Attesa, ricarica opportunistica, ricarica obbligatoria, pronta o a rischio |
| Avvio programmato stimato | Ultimo orario utile calcolato per iniziare la ricarica |

### Switch

| Switch | Funzione |
|---|---|
| Master Stop | Blocca la ricarica e revoca l'autorizzazione |
| Forza Ricarica | Carica fino al target SOC veicolo con bilanciamento contrattuale |
| Controller Solare Attivo | Abilita o disabilita la gestione del surplus FV |
| Ricarica Notturna F3 | Abilita o disabilita la modalità off-peak |
| Partenza programmata | Abilita il piano “Auto pronta entro” |

### Data e ora

| Entità | Funzione |
|---|---|
| Auto pronta entro | Scadenza modificabile manualmente o tramite `datetime.set_value` |
| Auto pronta entro – bozza | Selettore sicuro per la plancia; non modifica il piano fino alla conferma |

### Pulsanti

| Pulsante | Funzione |
|---|---|
| Conferma e attiva partenza | Valida la bozza, applica la scadenza e abilita il piano in un’unica operazione |
| Annulla modifica partenza | Ripristina nella bozza la scadenza attualmente attiva |

### Number

| Number | Intervallo | Valore iniziale |
|---|---:|---:|
| Target SOC utente | 10–100% | 50% |
| Target SOC veicolo | 20–100% | 80% |
| Limite operativo potenza totale | 1500–22000 W | 5700 W |
| Import rete permesso / offset FV | -500–+500 W | 200 W |
| Limite operativo potenza totale F3 | 1000–22000 W | 3000 W |
| Capacità utile batteria | 1–250 kWh | 60 kWh |

Il target utente non può superare il target veicolo. Un offset FV negativo
richiede un margine di esportazione: per esempio `-200 W` mira a mantenere
circa 200 W ceduti alla rete.

Il limite operativo è il **tetto totale desiderato per casa e wallbox**, non il
valore nominale del contratto e non un obiettivo di consumo garantito. Va scelto
lasciando l'eventuale tolleranza del contatore come buffer. La potenza reale può
restare più bassa per i consumi domestici, la tensione effettiva, i limiti
interni della wallbox o la corrente richiesta dall'auto.

### Azioni

Con una sola istanza il campo `config_entry_id` è facoltativo. Con più auto va
selezionata l'istanza nell'editor visuale dell'azione; Home Assistant aggiunge il
relativo `config_entry_id` allo YAML.

```yaml
action: supersmart_ev_charging.authorize_charging
```

```yaml
action: supersmart_ev_charging.revoke_charging
```

```yaml
action: supersmart_ev_charging.set_charge_limit
data:
  config_entry_id: YOUR_CONFIG_ENTRY_ID
  current_a: 10
```

`current_a` accetta valori da 6 a 32 A.

## Schema del processo interno

```text
Cambio di stato o controllo periodico ogni 30 s
                         │
                         ▼
             Lettura e validazione ingressi
                         │
              dati critici non validi
                         └──────────────→ nessun nuovo comando
                         │ validi
                         ▼
Veicolo scollegato / wallbox idle? ── sì ─→ reset completo
                         │ no
                         ▼
Master Stop? ─────────────── sì ─→ Pausa + revoca autorizzazione
                         │ no
                         ▼
SOC ≥ target veicolo? ────── sì ─→ Stop assoluto + revoca
                         │ no
                         ▼
Forza Ricarica? ───────────── sì ─→ Normale + target veicolo
                         │ no        + bilanciamento contratto
                         ▼
Ultimo avvio per partenza? ── sì ─→ Normale + target veicolo
                         │ no        + bilanciamento contratto
                         ▼
Surplus FV utilizzabile? ──── sì ─→ Solare + target veicolo
                         │ no        + regolazione incrementale
                         ▼
Sessione Notte F3 e fascia terminata?
                         ├─ sì ─→ Pausa + revoca autorizzazione
                         │ no
                         ▼
Fascia off-peak + notte? ──── sì ─→ Normale + target utente
                         │ no        + limite potenza notturna
                         ▼
                        IDLE
```

Le decisioni sono serializzate per evitare comandi MQTT sovrapposti.
Lo switch **Ricarica Notturna F3** abilita stabilmente la funzione e rimane
acceso tra una sessione e l'altra. Quando la fascia passa da F3 a F1/F2,
l'integrazione termina invece la sola sessione notturna, revoca
l'autorizzazione e registra **Fascia F3 terminata** come motivo dell'arresto.

In F3, una sessione notturna già avviata continua a rispettare il limite di
potenza notturno e il target F3 effettivo anche dopo l'alba. Al raggiungimento
del target si ferma. Se il surplus FV è sufficiente, può ripartire in modalità
solare verso il target veicolo. L'avvio di una nuova sessione F3 richiede il
sole sotto l'orizzonte.

### Bilanciamento e calcolo FV

In Forza Ricarica e di notte, la corrente disponibile deriva dalla potenza
selezionata meno il consumo della casa:

```text
consumo_casa          = max(potenza_totale - potenza_wallbox, 0)
corrente_disponibile = (limite_potenza - consumo_casa) / tensione
```

In modalità FV il controller corregge la corrente già erogata:

```text
delta_A      = (-potenza_rete + offset_import) / tensione
corrente_ora = potenza_wallbox / tensione
target_A     = corrente_ora + delta_A
```

La ricarica FV parte con almeno 7 A disponibili per 30 secondi e si arresta se
il target scende sotto 5,5 A per 60 secondi. Il minimo operativo è 6 A; il
massimo è 25 A in FV e 32 A in Forza/notte. Un nuovo limite viene inviato solo
se varia di almeno 0,5 A.

### Target SOC e stime

- **Forza Ricarica e FV:** target SOC veicolo.
- **Ricarica notturna:** target SOC utente.

La stima del tempo usa:

```text
((target SOC - SOC attuale) / 100 × capacità utile kWh) / potenza wallbox kW
```

Il rendimento è assunto pari al 100%. Sotto 100 W, tempo rimanente e fine
stimata non sono disponibili.

Se viene configurata l'entità limite di carica dell'auto, una modifica fatta
dall'integrazione viene inviata al veicolo dopo 3 secondi, così l'auto ha tempo
di attivarsi. Una modifica proveniente dall'auto o dalla relativa app aggiorna
invece immediatamente il target dell'integrazione.

## Diagramma completo

![Diagramma del flusso SuperSmart EV Charging](assets/ev_energy_manager_flow.svg)

## Licenza

MIT License — vedi [LICENSE](LICENSE).
