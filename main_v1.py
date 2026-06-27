from fastapi import FastAPI, HTTPException, Request, Depends
import uvicorn
from pydantic import BaseModel, Field
import aiosqlite
import random
from datetime import datetime
import os
import jwt
from dotenv import load_dotenv
from werkzeug.security import generate_password_hash, check_password_hash
import json
from pathlib import Path
import uuid

load_dotenv("confidante.env")

app = FastAPI()
SECRET = os.environ.get("JWT_SECRET")

places = ["Sin City", "Aerial 87T", "Mariana Mega-slum(MMS)", "New Angeles", "MollyMart", "Dam Town"]
bus_companies = ["Telstra", "Rocket Bus", "Emiratis", "Michael Bay's"]

class Ticket(BaseModel):
    model_config = {"frozen": True}

    start_point: str
    destination: str
    est_duration_in_mins: int
    bus_company: str
    seat_number: str    # like "12C" or "8B"
    date_time: int

class AirBus(BaseModel):
    no_of_tickets: int
    drivers: list
    food_service: bool

class AuthInfo(BaseModel):
    username: str = Field(min_length=5)
    password: str = Field(min_length=12)

@app.post("/authenticate")
async def authenticate(auth_info: AuthInfo):
    for letter in auth_info.password:
        if letter.isdigit():
            break
    else:
        raise HTTPException(422, "password needs to have at least one number")

    conn = await aiosqlite.connect("bus_system.db")
    await conn.execute("create table if not exists auth_table ("
                       "user_id integer primary key, "
                       "username text UNIQUE, "
                       "password text)")
    hashed_pass = generate_password_hash(auth_info.password)
    try:
        await conn.execute("insert into auth_table (username, password) values (?, ?)",
                           (auth_info.username, hashed_pass))
        await conn.commit()
        await conn.close()
        payload = {
            "user": auth_info.username,
            "exp": datetime.now().timestamp() + 604_800
        }
        return {"message": "you have been successfully logged in",
                "jwt (don't lose this)": jwt.encode(payload, SECRET, "HS256")}
    except aiosqlite.IntegrityError:
        await conn.commit()
        await conn.close()
        raise HTTPException(422, "sorry g, that username is already taken")

async def helper_jwt(request: Request):
    try:
        jw_token = request.headers["Authorization"].split(" ")[1]
    except (KeyError, IndexError):
        raise HTTPException(400, "you forgot to enter the JWT")
    payload = jwt.decode(jw_token, SECRET, algorithms=["HS256"], options={"verify_exp": False})

    conn = await aiosqlite.connect("bus_system.db")
    cursor = await conn.execute("select username from auth_table where username = ?",
                                (payload["user"],))
    fetch = await cursor.fetchone()
    await conn.commit()
    await conn.close()
    if fetch is None:
        raise HTTPException(403, "man, your JWT don't match a username in our records")
    if datetime.now().timestamp() >= payload["exp"]:
        raise HTTPException(401, "sorry g, your JWT has expired")
    return payload

async def vip_jwt(request: Request):
    payload = await helper_jwt(request)
    admin_handles = [os.environ.get("ADMIN1"), os.environ.get("ADMIN2"), os.environ.get("ADMIN3")]
    if payload["user"] not in admin_handles:
        raise HTTPException(403, "only admins can enter this route")

# THIS DEPENDENCIES THING means that if the code in the function above RAISES (not returns) something
# then the route functions that are DEPENDENT on it don't run their code

@app.post("/make_bus_tour", dependencies=[Depends(vip_jwt)])
async def make_bus_tour(airbus_tour: AirBus):
    conn = await aiosqlite.connect("bus_system.db")
    await conn.execute("create table if not exists bus_tours ("
                   "bus_id integer primary key, "
                   "no_of_tickets integer, "
                   "drivers text, "
                   "food_service integer)")
    await conn.execute("insert into bus_tours (no_of_tickets, drivers, food_service) values (?, ?, ?)",
                   (airbus_tour.no_of_tickets, str(airbus_tour.drivers), airbus_tour.food_service))
    await conn.commit()
    await conn.close()
    return {"message": "bus tour created successfully"}

async def generating():
    starting_point = random.choice(places)
    destination = random.choice(places)
    if starting_point == destination:
        while starting_point == destination:
            starting_point = random.choice(places)
            destination = random.choice(places)

    company = random.choice(bus_companies)
    duration_in_mins = random.randint(40, 180)
    seat_number = str(random.randint(10, 90)) + random.choice(["A", "B", "C", "D", "E", "F"])
    date_n_time = datetime.now()
    timestamp_min = int(date_n_time.timestamp())
    timestamp_max = timestamp_min + 3_880_000
    randomising = random.randint(timestamp_min, timestamp_max)

    obeejay = Ticket(start_point=starting_point, destination=destination, est_duration_in_mins=duration_in_mins,
                     bus_company=company, seat_number=seat_number, date_time=randomising)
    return obeejay

@app.get("/ticket_generator/{bus_id}", dependencies=[Depends(vip_jwt)])
async def ticket_generator(bus_id):
    conn = await aiosqlite.connect("bus_system.db")
    cursor = await conn.execute("select no_of_tickets from bus_tours where bus_id = ?",
                   (bus_id,))
    fetch = await cursor.fetchone()
    if fetch is None:
        await conn.commit()
        await conn.close()
        raise HTTPException(404, "number of tickets not found")
    no_of_tickets = fetch[0]

    ticket_list = set()
    while len(ticket_list) < no_of_tickets:
        ticket = await generating()
        ticket_list.add(ticket)
    ticket_list = list(ticket_list)

    await conn.execute("create table if not exists tickets ("
                   "ticket_id integer primary key, "
                   "start_point text, "
                   "destination text, "
                   "duration_in_mins integer, "
                   "bus_company text, "
                   "seat_number text, "
                   "date_time text, "
                       "UNIQUE(start_point, destination, duration_in_mins, bus_company, seat_number, "
                       "date_time))")

    for t_obj in ticket_list:
        await conn.execute("insert into tickets (start_point, destination, duration_in_mins, bus_company, "
                       "seat_number, date_time) values (?,?,?,?,?,?)",
                       (t_obj.start_point, t_obj.destination, t_obj.est_duration_in_mins,
                        t_obj.bus_company, t_obj.seat_number, t_obj.date_time))

    await conn.commit()
    await conn.close()
    return "tickets made successfully"


@app.get("/make_board", dependencies=[Depends(vip_jwt)])
async def make_board():
    conn = await aiosqlite.connect("bus_system.db")
    date_t = datetime.now()
    stamp = int(date_t.timestamp())
    try:
        cursor = await conn.execute("select * from tickets where date_time > ? limit 10",
                                    (stamp,))
        fetch = await cursor.fetchall()
        await conn.commit()
        await conn.close()
    except AttributeError:
        await conn.commit()
        await conn.close()
        raise HTTPException(404, "sorry g, we've ran out of upcoming tickets")

    board = [] # this data structure would get saved in a JSON file
    for x in range(10):
        board.append({
            "ticket_details": None,
            "ticket_price": None,
            "is_stellar": None
        })
    for row_index in range(len(fetch)):
        board[row_index]["ticket_details"] = fetch[row_index]

    target_file = Path("board_data.json")

    if target_file.is_file():
        raise HTTPException(400, "this file already exists, you don't have to remake it")
    else:
        with open("board_data.json", "w") as file:
            json.dump(board, file, indent=2)
        return "the board has been created"


async def price_generator(start_point, destination, days_away):
    base_value = 100.0
    pop_base_effect = (start_point - destination) / 100000 # these are the populations being minused
    base_value += pop_base_effect
    base_value -= days_away
    if base_value < 0:
        base_value += 12
    return base_value

@app.get("/pricing_algorithm", dependencies=[Depends(vip_jwt)])
async def pricing_algorithm():
    target_file = Path("board_data.json")

    if not target_file.is_file():
        raise HTTPException(403, "dude, you need to create the board first")

    with open("board_data.json", "r") as file:
        board_data = json.load(file)
    with open("population.json", "r") as pop_file:
        pop_data = json.load(pop_file)

    start_points = []
    destinations = []

    for dic in board_data:
        start_points.append(dic["ticket_details"][1])
        destinations.append(dic["ticket_details"][2])

    start_points_pop = [pop_data[loco] for loco in start_points]
    destinations_pop = [pop_data[loco] for loco in destinations]

    ticket_timestamps = [dicto["ticket_details"][6] for dicto in board_data]
    today = datetime.now()
    stamp = today.timestamp()
    days_away_list = []
    for timestamp in ticket_timestamps:
        diff = int(timestamp) - int(stamp)
        days_away = int(diff / 86_400)
        days_away_list.append(days_away)

    zipped_data = list(zip(start_points_pop, destinations_pop, days_away_list))
    price_list = []

    for sub_t in zipped_data:
        price = await price_generator(sub_t[0], sub_t[1], sub_t[2])
        price_list.append(price)

    for diccy in range(len(board_data)):
        board_data[diccy]["ticket_price"] = price_list[diccy]

    sorted_board_data = sorted(board_data, key= lambda dick: dick["ticket_price"])
    magic_numbers = [0, 1, 2]
    for gear in range(len(sorted_board_data)):
        if gear in magic_numbers:
            sorted_board_data[gear]["is_stellar"] = True
        else:
            sorted_board_data[gear]["is_stellar"] = False

    with open("board_data.json", "w") as new_stuff:
        json.dump(sorted_board_data, new_stuff, indent=2)

    return "the prices have been generated"

@app.get("/json_to_db", dependencies=[Depends(vip_jwt)])
async def json_to_db():
    conn = await aiosqlite.connect("bus_system.db")
    await conn.execute("create table if not exists current_board ("
                       "item_id integer primary key, "
                       "id_string text, "
                       "ticket_id integer references tickets(ticket_id), "
                       "price real, "
                       "is_stellar integer, "
                       "quantity integer)")

    cursor = await conn.execute("select 1 from current_board limit 1")
    fetch = cursor.fetchone()
    if fetch:
        raise HTTPException(409, "dude the table and the rows in it already exist")

    with open("board_data.json", "r") as book:
        board_data = json.load(book)

    ticket_id_list = []
    for dic in board_data:
        inner = dic["ticket_details"]
        cursor = await conn.execute("select ticket_id from tickets where start_point = ? AND destination = ? "
                                    "AND duration_in_mins = ? AND bus_company = ? AND seat_number = ? "
                                    "AND date_time = ?", (inner[1], inner[2], inner[3], inner[4], inner[5],
                                                      inner[6]))
        fetch = await cursor.fetchone()
        if fetch is None:
            raise HTTPException(404, "jiraiya died in vain")
        ticket_id_list.append(fetch[0])

    id_string_list = []
    for x in range(10):
        id_string = str(uuid.uuid4())
        id_string_list.append(id_string[:12])

    quantity_list = []
    for dic in board_data:
        if dic["is_stellar"]:
           quantity_list.append(1)
        else:
            quantity_list.append(random.randint(5, 10))

    for x in range(len(board_data)):
        await conn.execute("insert into current_board (id_string, ticket_id, price, is_stellar, quantity) "
                           "values (?, ?, ?, ?, ?)", (id_string_list[x], ticket_id_list[x],
                                                      board_data[x]["ticket_price"],
                                                      board_data[x]["is_stellar"], quantity_list[x]))
    await conn.commit()
    await conn.close()
    return "the table has been populated"

@app.get("/url_generator", dependencies=[Depends(helper_jwt)])
async def url_generator(request: Request):
    conn = await aiosqlite.connect("bus_system.db")
    identifiers = []
    for x in range(10):
        cursor = await conn.execute("select id_string from current_board where item_id = ?",
                           (x+1,))
        fetch = await cursor.fetchone()
        if fetch is None:
            raise HTTPException(404, f"the {x+1}th row wasn't found, so the whole operation"
                                     f"is blocked")
        identifiers.append(fetch[0])
    await conn.commit()
    await conn.close()
    with open("board_data.json", "r") as file:
        board_data = json.load(file)

    link_list = [] # haha see what i did there *_*
    for index in range(len(identifiers)):
        link_list.append(str(request.url_for("buy_ticket", id_string=identifiers[index])))
    full_package = list(zip(link_list, board_data))
    return full_package

@app.get("/buy_ticket/{id_string}", dependencies=[Depends(helper_jwt)])
async def buy_ticket(id_string):
    conn = await aiosqlite.connect("bus_system.db")
    cursor = await conn.execute("UPDATE current_board set quantity = quantity - 1 where id_string = ?",
                       (id_string,))
    fetch = cursor.rowcount
    await conn.execute("delete from current_board where quantity = 0")
    await conn.commit()
    await conn.close()
    if fetch > 0:
        return f"congratulations, you've got the ticket! {fetch}"
    else:
        return "shiiii, looks like someone beat you to the chase, the ticket is sold out"
    # LOG EACH PURCHASE IN A FILE BY GETTING THE BUYER'S USERNAME AND WHAT THEY BOUGHT

if __name__ == "__main__":
    uvicorn.run("main:app", reload=True)