# Breakeven: web interface

React pages that read a Django REST API with a SQLite database. Visitors see the results of the
final test. Analysts review synthetic transactions, and the manager compares expected costs.

## Start the API

It needs Python 3.12 or later and Node.js. In the folder `web/backend` (Windows PowerShell):

```powershell
python -m venv venv
.\venv\Scripts\python.exe -m pip install -r requirements.txt
.\venv\Scripts\python.exe manage.py migrate
.\venv\Scripts\python.exe manage.py shell -c "exec(open('create_data.py').read())"
.\venv\Scripts\python.exe manage.py runserver localhost:8000
```

`create_data.py` fills the database. If there are already reviews, it changes nothing. To start
again, stop the API, delete `db.sqlite3` and repeat the last three commands. It also creates the users
`sofia` and `miguel` (analysts) and `nelson` (manager), with the demo password written in that
file. These accounts are only for a local demonstration.

## Start the pages

In another terminal, in the folder `web/frontend`:

```powershell
npm install
npm run dev
```

Open <http://localhost:5173>. Use `localhost` and not `127.0.0.1`, because the session cookie
belongs to that name.

## Tests

```powershell
.\venv\Scripts\python.exe manage.py test
```

They cover the permissions of each profile, the review rules, the expected costs and the random
number generators.

## Synthetic data

The transactions come from the generators in `backend/fraud/random_numbers.py`: a linear
congruential generator, inverse transform, acceptance-rejection and a mixture. The parameters
were chosen by hand and no row of the IEEE-CIS dataset is used. The probabilities are also
synthetic, so the interface does not run the trained model.
