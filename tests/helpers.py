from datetime import date, datetime

from flyli.models import Leg, Passengers, SearchRequest


def leg(direction, day, dep, arr, price, airline="Royal Air Maroc",
        origin=None, destination=None, number=""):
    y, m, d = day
    dh, dm = dep
    ah, am = arr
    o = origin or ("ORY" if direction == "aller" else "CMN")
    t = destination or ("CMN" if direction == "aller" else "ORY")
    dep_dt = datetime(y, m, d, dh, dm)
    arr_dt = datetime(y, m, d, ah, am)
    if arr_dt <= dep_dt:  # arrivée le lendemain
        arr_dt = arr_dt.replace(day=d + 1)
    return Leg(direction=direction, origin=o, destination=t, departure=dep_dt,
               arrival=arr_dt, airline=airline, price=float(price), flight_number=number)


def request(**kw):
    base = dict(destination="CMN", origins=("ORY",), target_date=date(2027, 1, 27),
                date_flex=3, stay_days=7, stay_flex=2,
                passengers=Passengers(adults=2, children=1), checked_bags_per_pax=0)
    base.update(kw)
    return SearchRequest(**base)
