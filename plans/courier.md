# courier
The office of a small courier firm that sends one van around town.

## depot
Holds the parcels that wait at the depot, each with its weight and with how many blocks east and north of the depot it must go: book 0.8 kg, 2 east and 1 north; lamp 2.5 kg, 3 east and 1 north; chair 6.0 kg, 5 east and 2 north; kite 1.2 kg, 2 east and 6 north. Other modules look up the weight and the address of a parcel by its name.
interface: weight(parcel) returns grams as an int; address(parcel) returns the blocks as a tuple (east, north)
demo: print the weight of lamp in grams and how many blocks north it must go, separated by a space
expect: 2500 1

## zoning (uses depot)
Here `zone` tells which of the three zones of the town a parcel goes to. The near zone reaches 3 blocks east and 2 blocks north, the middle zone reaches 6 blocks east and 5 blocks north, and everything beyond that is the far zone. An address on the edge of a zone still belongs to it.
interface: zone(parcel) returns 1 for near, 2 for middle and 3 for far
demo: print the zones of lamp and kite as the words near, middle or far, separated by a space
expect: near far

## porter (uses depot)
Works out how long it takes to hand over a parcel at the door: two minutes, and one more minute for every full kilogram it weighs.
interface: duration(parcel) returns minutes as an int
demo: print how many minutes it takes to hand over lamp
expect: 4

## routes (uses zoning, porter)
The van takes a group of parcels on one trip, and `order` decides in which order it delivers them. It serves the near zone first, then the middle zone, then the far zone. Within a zone the parcel that is quickest to hand over goes first, and equally quick ones go in order of name.
interface: order(group) takes a list of parcel names and returns a new list of them, the first delivery first
demo: print the order in which the van delivers kite, chair, lamp and book, separated by spaces
expect: book lamp chair kite

## timetable (uses porter, routes)
Here `arrival` tells when the van reaches the door of one parcel on a trip. The van leaves the depot at 9:00, drives ten minutes to the first door, hands over the parcel, drives ten minutes to the next door, and so on.
interface: arrival(group, parcel) takes the list of parcels on the trip and one of them, and returns the time in minutes after midnight as an int
demo: the van takes kite, chair, lamp and book; print how many minutes after 9:00 it reaches the door for kite
expect: 54

## tariffs (uses zoning, routes)
Works out what a customer pays for a parcel on a trip: 4.00 in the near zone, 6.00 in the middle zone and 9.00 in the far zone. The parcel that is delivered last on the trip gets twenty percent off.
interface: price(group, parcel) takes the list of parcels on the trip and one of them, and returns the price in cents as an int
demo: the van takes kite, chair, lamp and book; print the prices of kite and lamp in cents, separated by a space
expect: 720 400

## complaints (uses timetable, tariffs)
A parcel is late when the van reaches its door after 9:30. For a late parcel `refund` gives the customer half of what they paid, and for any other parcel nothing.
interface: refund(group, parcel) takes the list of parcels on the trip and one of them, and returns the money to give back in cents as an int
demo: the van takes kite, chair, lamp and book; print the refunds for kite and lamp in cents, separated by a space
expect: 360 0

## ledger (uses tariffs, complaints)
Works out what the firm earns with a whole trip: what the customers pay for all its parcels, minus all the refunds.
interface: earnings(group) takes the list of parcels on the trip and returns the money in cents as an int
demo: the van takes kite, chair, lamp and book; print what the firm earns with the trip in cents
expect: 1460
