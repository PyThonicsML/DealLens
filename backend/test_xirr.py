import datetime
import pyxirr
from app.services.returns import generate_annual_dates

dates = generate_annual_dates(datetime.date(2025, 1, 1), 10)
cf_11_5 = [-1321715.33, -402639.06, 394426.58, 65066.77, 72758.60, 80681.19, 88841.46, 97246.53, 105903.75, 2906382.11]
print("Base:", pyxirr.xirr(dates, cf_11_5))

cf_target = [-1425000.00, -402639.06, 394426.58, 65066.77, 72758.60, 80681.19, 88841.46, 97246.53, 105903.75, 2906382.11]
print("Target:", pyxirr.xirr(dates, cf_target))

# To get Target LP EM and GP EM... GP EM target is 9.88, LP EM target is 1.96.
