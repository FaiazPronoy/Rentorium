"""
Where a listing can be: the 64 districts of Bangladesh, grouped by division.

Each district carries the centre of its main town, which is where the map puts a listing
when its neighbourhood is not one of the AREAS below. AREAS are only suggestions in the
form: an owner can type any neighbourhood, union or road.
"""

DIVISIONS = [
    ('Dhaka', [
        ('Dhaka', 23.8103, 90.4125), ('Faridpur', 23.6070, 89.8429), ('Gazipur', 23.9999, 90.4203),
        ('Gopalganj', 23.0050, 89.8266), ('Kishoreganj', 24.4449, 90.7766), ('Madaripur', 23.1641, 90.1896),
        ('Manikganj', 23.8644, 90.0047), ('Munshiganj', 23.5422, 90.5305), ('Narayanganj', 23.6238, 90.5000),
        ('Narsingdi', 23.9322, 90.7151), ('Rajbari', 23.7574, 89.6445), ('Shariatpur', 23.2423, 90.4348),
        ('Tangail', 24.2513, 89.9167),
    ]),
    ('Chattogram', [
        ('Bandarban', 22.1953, 92.2184), ('Brahmanbaria', 23.9571, 91.1119), ('Chandpur', 23.2333, 90.6713),
        ('Chattogram', 22.3569, 91.7832), ('Cumilla', 23.4607, 91.1809), ("Cox's Bazar", 21.4272, 92.0058),
        ('Feni', 23.0159, 91.3976), ('Khagrachhari', 23.1193, 91.9847), ('Lakshmipur', 22.9447, 90.8282),
        ('Noakhali', 22.8696, 91.0995), ('Rangamati', 22.6533, 92.1789),
    ]),
    ('Rajshahi', [
        ('Bogura', 24.8465, 89.3773), ('Chapainawabganj', 24.5965, 88.2776), ('Joypurhat', 25.0968, 89.0227),
        ('Naogaon', 24.7936, 88.9318), ('Natore', 24.4206, 89.0003), ('Pabna', 24.0064, 89.2372),
        ('Rajshahi', 24.3745, 88.6042), ('Sirajganj', 24.4534, 89.7007),
    ]),
    ('Khulna', [
        ('Bagerhat', 22.6516, 89.7859), ('Chuadanga', 23.6402, 88.8418), ('Jashore', 23.1664, 89.2081),
        ('Jhenaidah', 23.5450, 89.1726), ('Khulna', 22.8456, 89.5403), ('Kushtia', 23.9013, 89.1204),
        ('Magura', 23.4873, 89.4199), ('Meherpur', 23.7622, 88.6318), ('Narail', 23.1725, 89.5126),
        ('Satkhira', 22.7185, 89.0705),
    ]),
    ('Barishal', [
        ('Barguna', 22.1591, 90.1255), ('Barishal', 22.7010, 90.3535), ('Bhola', 22.6859, 90.6482),
        ('Jhalokathi', 22.6406, 90.1987), ('Patuakhali', 22.3596, 90.3299), ('Pirojpur', 22.5841, 89.9720),
    ]),
    ('Sylhet', [
        ('Habiganj', 24.3745, 91.4155), ('Moulvibazar', 24.4829, 91.7774), ('Sunamganj', 25.0715, 91.3992),
        ('Sylhet', 24.8949, 91.8687),
    ]),
    ('Rangpur', [
        ('Dinajpur', 25.6217, 88.6354), ('Gaibandha', 25.3288, 89.5285), ('Kurigram', 25.8072, 89.6295),
        ('Lalmonirhat', 25.9923, 89.2847), ('Nilphamari', 25.9318, 88.8560), ('Panchagarh', 26.3411, 88.5542),
        ('Rangpur', 25.7439, 89.2752), ('Thakurgaon', 26.0336, 88.4616),
    ]),
    ('Mymensingh', [
        ('Jamalpur', 24.9375, 89.9372), ('Mymensingh', 24.7471, 90.4203), ('Netrokona', 24.8703, 90.7279),
        ('Sherpur', 25.0205, 90.0153),
    ]),
]

DISTRICT_CENTRES = {name: (lat, lng) for _, districts in DIVISIONS for name, lat, lng in districts}
DIVISION_OF = {name: division for division, districts in DIVISIONS for name, _, _ in districts}

# Grouped choices: the district select shows each division as a heading.
DISTRICT_CHOICES = tuple(
    (f'{division} division', tuple((name, name) for name, _, _ in districts))
    for division, districts in DIVISIONS
)

# Neighbourhoods offered as suggestions, with a centre where we know one.
AREAS = {
    'Dhaka': {
        'Gulshan': (23.7925, 90.4078), 'Banani': (23.7940, 90.4043), 'Baridhara': (23.8000, 90.4200),
        'Dhanmondi': (23.7461, 90.3742), 'Lalmatia': (23.7550, 90.3680), 'Mohammadpur': (23.7660, 90.3580),
        'Bashundhara R/A': (23.8193, 90.4526), 'Uttara': (23.8759, 90.3795), 'Mirpur': (23.8223, 90.3654),
        'Mohakhali': (23.7780, 90.4050), 'Tejgaon': (23.7640, 90.3920), 'Badda': (23.7806, 90.4265),
        'Rampura': (23.7620, 90.4220), 'Khilgaon': (23.7520, 90.4250), 'Motijheel': (23.7330, 90.4172),
        'Wari': (23.7180, 90.4190), 'Old Dhaka': (23.7100, 90.4070),
    },
    'Chattogram': {
        'Agrabad': (22.3252, 91.8123), 'Nasirabad': (22.3660, 91.8230), 'Khulshi': (22.3600, 91.8060),
        'Panchlaish': (22.3660, 91.8340), 'GEC Circle': (22.3590, 91.8220), 'Halishahar': (22.3270, 91.7790),
        'Chawkbazar': (22.3530, 91.8370),
    },
    'Sylhet': {
        'Zindabazar': (24.8949, 91.8687), 'Amberkhana': (24.9040, 91.8690), 'Uposhohor': (24.8880, 91.8850),
        'Shibganj': (24.8970, 91.8920),
    },
    'Rajshahi': {'Shaheb Bazar': (24.3660, 88.6000), 'Uposhohor': (24.3800, 88.6170), 'Kazla': (24.3700, 88.6330)},
    'Khulna': {'Sonadanga': (22.8180, 89.5410), 'Khalishpur': (22.8530, 89.5370), 'Boyra': (22.8350, 89.5400)},
    'Barishal': {'Sadar Road': (22.7020, 90.3700), 'Nathullabad': (22.7180, 90.3650)},
    'Rangpur': {'Jahaj Company More': (25.7470, 89.2510), 'Dhap': (25.7550, 89.2550)},
    'Mymensingh': {'Ganginarpar': (24.7530, 90.4040), 'Charpara': (24.7600, 90.4060)},
    'Gazipur': {'Tongi': (23.8920, 90.4050), 'Joydebpur': (23.9990, 90.4200), 'Board Bazar': (23.9470, 90.3800)},
    'Narayanganj': {'Chashara': (23.6230, 90.5000), 'Fatullah': (23.6420, 90.4900)},
    'Cumilla': {'Kandirpar': (23.4600, 91.1810), 'Jhawtola': (23.4600, 91.1750)},
    "Cox's Bazar": {'Kolatoli': (21.4220, 92.0090), 'Sugandha Point': (21.4180, 92.0110)},
}

AREA_CENTRES = {(district, area): point for district, areas in AREAS.items() for area, point in areas.items()}
AREA_NAMES = sorted({area for areas in AREAS.values() for area in areas})
