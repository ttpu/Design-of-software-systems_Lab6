# UML behavioural diagrams: Tashkent bike sharing network

Laboratory work 6 (UML behavioural diagrams). The project is the **bike sharing network from Laboratory work 5**
(class diagram in [`lab5-class-diagram/`](lab5-class-diagram/)).

TR of the project:

> Tashkent bike network has stations. Every station has a fixed number of docks and a dock holds at most one bike. A rider takes a bike from any station and returns it to any free dock of any station. Every ride is recorded with start station, end station and times. First 15 minutes are free, after that the rider pays 500 sum for every started 5 minutes, but not more than 20 000 sum per ride. One rider can have one active ride only. A bike sent to repair stays in its dock and nobody can take it. The manager sees how many free docks each station has.

## Q1. Actors and system boundary

| Who | Actor? | Why |
|---|---|---|
| **Rider** | yes | a role, uses the system from outside: takes and returns bikes |
| **Manager** | yes | a role, uses the system from outside: sees free docks, sends bikes to repair |
| Station, Dock, Bike, Ride, Network, ReceiptPrinter | no | these are classes of my system, they are inside the boundary |
| payment service, SMS gateway | not in this TR | the TR only says the fee is calculated and printed on the receipt, there is no other system |

I found 2 actors (Rider and Manager).

## Q2, Q3. Use case diagram

![Use case diagram](diagrams/usecase_bike_sharing.png)

Source: [`diagrams/usecase_bike_sharing.puml`](diagrams/usecase_bike_sharing.puml) (PlantUML).

| Use case | Actor | One goal of the actor |
|---|---|---|
| Take a bike | Rider | get a free bike from a station |
| Return a bike | Rider | park the bike in a free dock and finish the ride |
| Pay ride fee | Rider | pay for the ride (included in "Return a bike") |
| Get redirect to another station | Rider | find a free dock when the station is full (extends "Return a bike") |
| View station report | Manager | see how many free docks every station has |
| Send bike to repair | Manager | take a docked bike out of service |
| Finish bike repair | Manager | make a repaired bike available again |

That is 7 use cases, every actor has lines and every use case has an actor.
Steps like "choose a station" or "print the receipt" are not use cases, they are parts of the goals above.

## Q4. Description of the use case "Return a bike"

| Row | Content |
|---|---|
| **Actors** | Rider |
| **Precondition** | The rider has an active ride (a bike was taken and is on the road). |
| **Main flow** | 1. The rider asks the system to return the bike at a station.<br>2. The system parks the bike in a free dock of the station.<br>3. The system closes the ride with the end station and the end time.<br>4. The system calculates the fee of the ride (first 15 minutes are free).<br>5. The system prints the receipt for the rider. |
| **Alternative flow** | **2a.** The station has no free dock: the system refuses, the ride keeps running and the failed return is counted.<br>**2b.** It is the second failed return of the same ride: the system also offers the station with the most free docks. The rider returns the bike there and the flow continues at step 2. |
| **Postcondition** | The bike is in a dock and available again, the ride is finished, the fee is charged, the receipt is printed and the rider has no active ride. |

## Q5, Q6. Sequence diagram of the main flow

![Sequence diagram](diagrams/sequence_return_bike.png)

Source: [`diagrams/sequence_return_bike.mmd`](diagrams/sequence_return_bike.mmd) (Mermaid).

The five steps of the main flow are the five calls from top to bottom (`return_bike`, `dock_bike`, `finish`, `fee`, `print`).
The `alt` frame has two guards (station has a free dock / station is full), the `opt` frame runs only when `failed_returns >= 2`.

## Q7. Message to Class.method

I checked every arrow against the Lab 5 class diagram. Every receiving class has the method, so the class diagram did **not** change.

| Message in the sequence diagram | Class.method | In Lab 5 diagram |
|---|---|---|
| `return_bike(rider, station, now)` | `Network.return_bike` | yes |
| `dock_bike(bike)` | `Station.dock_bike` | yes |
| `finish(station, now)` | `Ride.finish` | yes |
| `fee()` | `Ride.fee` | yes |
| `print(ride)` | `ReceiptPrinter.print` | yes |
| `add_failed_return()` | `Ride.add_failed_return` | yes |
| `best_station()` | `Network.best_station` (private) | yes |

The dashed return arrows (`dock`, `fee`, `failed_returns`, `ride`, `StationFullError`) are values that come back, not methods.

## Q8, Q9. State diagram of the class Ride

![State diagram](diagrams/state_ride.png)

Source: [`diagrams/state_ride.mmd`](diagrams/state_ride.mmd) (Mermaid).

`Ride` changes over time: it is active, can be refused, redirected and finished. Its states are
**Active**, **ReturnRefused**, **Redirected** and **Finished**, with a start dot and an end dot.

| # | From | event [guard] / action | To |
|---|---|---|---|
| 1 | start | `take_bike` [no active ride and a free bike] / start clock | Active |
| 2 | Active | `return_ok` [dock is free] / dock bike, charge fee | Finished |
| 3 | Active | `return_full` [no free dock] / add_failed_return() | ReturnRefused |
| 4 | ReturnRefused | `return_ok` [dock is free] / dock bike, charge fee | Finished |
| 5 | ReturnRefused | `return_full` [failed_returns = 1] / add_failed_return(), offer redirect | Redirected |
| 6 | Redirected | `return_ok` [dock is free] / dock bike, charge fee | Finished |
| 7 | Redirected | `return_full` [failed_returns >= 2] / add_failed_return(), offer redirect | Redirected |
| 8 | Finished | `receipt_printed` / print receipt | end |

Two (state, event) pairs that are **not allowed** because the diagram has no arrow for them:

| State | Event | Why it is not allowed |
|---|---|---|
| Active | `take_bike` | a rider with an active ride cannot take a second bike |
| Finished | `return_full` | the bike is already docked, a finished ride cannot fail to return again |

## Q10. state_machine.py

`state_machine.py` has the `Enum` `State` and the dict `ALLOWED` with **8 entries**, one for every arrow of the diagram.
The start dot is the state `NEW` and the end dot is the state `CLOSED`.
Guards and actions are methods (`guard_<event>`, `action_<event>`), this is the optional part.

```
python state_machine.py
```

Output (happy path, forbidden event and false guard):

```
Happy path (two refused returns, then success):
  NEW --take_bike--> ACTIVE
    action: start clock
  ACTIVE --return_full--> RETURN_REFUSED
    action: add_failed_return() -> 1
  RETURN_REFUSED --return_full--> REDIRECTED
    action: add_failed_return() -> 2
    action: offer redirect
  REDIRECTED --return_ok--> FINISHED
    action: dock bike, charge fee
  FINISHED --receipt_printed--> CLOSED
    action: print receipt

Forbidden event (return_ok before the bike was taken):
  ValueError: return_ok not allowed in NEW

Guard is false (rider already has an active ride):
  ValueError: take_bike refused in NEW: guard is false
```

Tests: `pytest` (8 tests, they check for example that `ALLOWED` has 8 entries).

## My explanation

```
Why «include» and «extend» (Q3)

«include»: Return a bike -> Pay ride fee
    Every return closes the ride and charges the fee. A return without
    paying never happens, so the base use case ALWAYS needs it.
    Arrow: dashed, from the base (Return a bike) to the included one (Pay ride fee).

«extend»:  Get redirect to another station -> Return a bike
    A redirect happens only SOMETIMES: when the same ride found the station
    full two times. "Return a bike" works fine without it.
    Arrow: dashed, from the extension (Get redirect) to the base (Return a bike).

The other use cases only have plain lines, I did not add more include or
extend because they would only make the diagram bigger.


How a missing arrow of the state diagram becomes a refused event in code

Every arrow of the diagram is one entry of ALLOWED = {(state, event): next_state}.
There is no arrow for (ACTIVE, take_bike), so that pair is not a key of ALLOWED.
fire() looks up (self.state, event). If the pair is not a key, it raises
    ValueError("take_bike not allowed in ACTIVE")
and the state does not change. So a missing arrow = a missing key = a refused
event, and the code needs no if for every state.
The guard of an arrow is a method (guard_take_bike, guard_return_ok ...). If it
returns False, the event is refused too. The guards [failed_returns = 1] and
[failed_returns >= 2] are kept by the states ReturnRefused and Redirected
themselves, so they have no extra check.
```

## Files

```
README.md
state_machine.py          Enum State + ALLOWED + RideMachine
tests/test_state_machine.py
diagrams/
    usecase_bike_sharing.puml / .png      use case diagram (PlantUML)
    sequence_return_bike.mmd / .png       sequence diagram (Mermaid)
    state_ride.mmd / .png                 state diagram (Mermaid)
lab5-class-diagram/
    bike_sharing.mmd / .png               class diagram from Lab 5 (not changed in Lab 6)
```

All PNG files are more than 1500 px wide.
