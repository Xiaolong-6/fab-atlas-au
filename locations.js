// Map points from OpenStreetMap contributors (ODbL), Mapcarta and cited address sources.
const places={
  "ANFF South Australia · Mawson Lakes": {
    "kind": "campus",
    "level": "Campus only",
    "zoom": 16,
    "coords": [
      -34.80999,
      138.61991
    ],
    "source": "https://mapcarta.com/W782393382",
    "query": "Future Industries Institute, Mawson Lakes Campus, Adelaide University, Mawson Lakes SA 5095, Australia"
  },
  "Queensland Microtechnology Facility": {
    "kind": "campus",
    "level": "Campus only",
    "zoom": 16,
    "coords": [
      -27.55322,
      153.05109
    ],
    "source": "https://mapcarta.com/W24853690",
    "query": "Griffith University N74 Nathan QLD, Australia"
  },
  "Microelectronics Research Group": {
    "kind": "campus",
    "level": "Campus only",
    "zoom": 16,
    "coords": [
      -31.980912,
      115.818004
    ],
    "source": "https://www.openstreetmap.org/way/4824667",
    "query": "University of Western Australia, 35 Stirling Highway, Crawley WA 6009, Australia"
  },
  "Flinders University Cleanroom": {
    "kind": "campus",
    "level": "Campus only",
    "zoom": 16,
    "coords": [
      -35.00796,
      138.57201
    ],
    "source": "https://mapcarta.com/W918518284",
    "query": "Nanostructures Clean Room, Level 5, Room 5.26, Flinders at Tonsley campus, 4 MAB Eastern Promenade, Tonsley SA 5042, Australia"
  },
  "OptoFab Adelaide": {
    "kind": "site",
    "level": "Building",
    "zoom": 18,
    "coords": [
      -34.91829,
      138.60504
    ],
    "source": "https://mapcarta.com/W106606553"
  },
  "ANFF Queensland – St Lucia": {
    "kind": "site",
    "level": "AIBN · one of two buildings",
    "zoom": 18,
    "coords": [
      -27.50063,
      153.01273
    ],
    "source": "https://mapcarta.com/W24404233"
  },
  "ANFF Queensland – Long Pocket": {
    "kind": "area",
    "level": "Long Pocket area",
    "zoom": 13,
    "coords": [
      -27.51946,
      153.00197
    ],
    "source": "https://mapcarta.com/N88800204",
    "query": "Level 3, Pandanus Building 1022, UQ Long Pocket, 80 Meiers Road, Indooroopilly QLD 4068, Australia"
  },
  "Central Analytical Research Facility": {
    "kind": "campus",
    "level": "Campus only",
    "zoom": 16,
    "coords": [
      -27.47724,
      153.02834
    ],
    "source": "https://mapcarta.com/W758850257",
    "query": "Main node, Science and Engineering Centre, QUT Gardens Point, 2 George Street, Brisbane QLD, Australia"
  },
  "Silanna UV LED Facility": {
    "kind": "area",
    "level": "Brisbane area",
    "zoom": 11,
    "coords": [
      -27.469,
      153.0235
    ],
    "source": "https://mapcarta.com/Brisbane/Map",
    "query": "Brisbane QLD, Australia"
  },
  "Focused Ion Beam Facility": {
    "kind": "campus",
    "level": "Bentley campus",
    "zoom": 16,
    "coords": [
      -32.00565,
      115.89271
    ],
    "source": "https://mapcarta.com/W5929280",
    "query": "Curtin University Bentley campus WA, Australia"
  },
  "ANFF ACT": {
    "kind": "campus",
    "level": "Campus only",
    "zoom": 16,
    "coords": [
      -35.28132,
      149.11821
    ],
    "source": "https://mapcarta.com/W279984863",
    "query": "Building 160 Research School of Physics ANU Canberra, Australia"
  },
  "Sydney Nano Foundry": {
    "kind": "site",
    "level": "Building",
    "zoom": 18,
    "coords": [
      -33.88843,
      151.18743
    ],
    "source": "https://mapcarta.com/W354290800"
  },
  "ANFF NSW – UNSW": {
    "kind": "site",
    "level": "Building",
    "zoom": 18,
    "coords": [
      -33.91818,
      151.2292
    ],
    "source": "https://mapcarta.com/W45489051"
  },
  "EpiBlu Foundry": {
    "kind": "area",
    "level": "Suburb only",
    "zoom": 13,
    "coords": [
      -33.83488,
      151.04712
    ],
    "source": "https://mapcarta.com/29041978",
    "query": "Silverwater, NSW, Australia"
  },
  "Centre for Accelerator Science · SIRIUS and ANTARES": {
    "kind": "campus",
    "level": "Lucas Heights campus",
    "zoom": 16,
    "coords": [
      -34.05125,
      150.97876
    ],
    "source": "https://mapcarta.com/es/W50874685",
    "query": "ANSTO Lucas Heights NSW, Australia"
  },
  "Melbourne Centre for Nanofabrication": {
    "kind": "site",
    "level": "Building",
    "zoom": 18,
    "coords": [
      -37.915858,
      145.143738
    ],
    "source": "https://www.openstreetmap.org/way/49036109"
  },
  "MicroNano Research Facility": {
    "kind": "campus",
    "level": "Campus only",
    "zoom": 16,
    "coords": [
      -37.80608,
      144.96391
    ],
    "source": "https://mapcarta.com/W773893268",
    "query": "RMIT Micro Nano Research Facility Melbourne, Australia"
  },
  "Printed Photovoltaics Facility": {
    "kind": "campus",
    "level": "Campus only",
    "zoom": 16,
    "coords": [
      -37.906526,
      145.132604
    ],
    "source": "https://www.openstreetmap.org/way/10670465",
    "query": "CSIRO Clayton, Research Way, Clayton VIC 3168, Australia"
  },
  "Quantum Diamond Foundry": {
    "kind": "area",
    "level": "Suburb only",
    "zoom": 13,
    "coords": [
      -37.90558,
      145.14556
    ],
    "source": "https://mapcarta.com/16655270",
    "query": "Co-Labs, Unit 2, 2 Acacia Place, Notting Hill VIC 3168, Australia"
  },
  "AMRF Semiconductor Advanced Packaging Facility": {
    "kind": "area",
    "level": "Proposed site · suburb only",
    "zoom": 13,
    "coords": [
      -33.9153,
      150.73252
    ],
    "source": "https://mapcarta.com/N9516069266",
    "query": "AMRF Building 2 development site, 215 Badgerys Creek Road, Bradfield NSW, Australia"
  },
  "QSi Fab 1 · Sovereign Semiconductor Manufacturing Facility": {
    "kind": "area",
    "level": "Proposed city",
    "zoom": 11,
    "coords": [
      -27.561,
      151.9534
    ],
    "source": "https://mapcarta.com/Toowoomba",
    "query": "Toowoomba QLD 4350, Australia"
  },
  "Halocell · Perovskite line upgrade": {
    "kind": "area",
    "level": "Suburb only",
    "zoom": 13,
    "coords": [
      -35.08167,
      147.41778
    ],
    "source": "https://mapcarta.com/16695608",
    "query": "Bomen, Wagga Wagga, NSW, Australia"
  },
  "Silex · Quantum Silicon Production Plant": {
    "kind": "campus",
    "level": "Lucas Heights campus",
    "zoom": 16,
    "coords": [
      -34.05125,
      150.97876
    ],
    "source": "https://mapcarta.com/es/W50874685",
    "query": "Lucas Heights Science and Technology Centre NSW, Australia"
  },
  "Nomad Atomics · Sovereign Manufacturing Facility": {
    "kind": "area",
    "level": "Suburb only",
    "zoom": 13,
    "coords": [
      -37.82039,
      145.00251
    ],
    "source": "https://mapcarta.com/16648976",
    "query": "Richmond, Victoria, Australia"
  },
  "Queensland Photon Detector Characterisation Facility": {
    "kind": "area",
    "level": "Brisbane area",
    "zoom": 11,
    "coords": [
      -27.469,
      153.0235
    ],
    "source": "https://mapcarta.com/Brisbane/Map",
    "query": "Brisbane QLD, Australia"
  },
  "Queensland Advanced Photonics Packaging Centre": {
    "kind": "campus",
    "level": "Campus only",
    "zoom": 16,
    "coords": [
      -27.52795,
      152.91244
    ],
    "source": "https://mapcarta.com/W22818799",
    "query": "CSIRO QCAT, 1 Technology Court, Pullenvale QLD 4069, Australia"
  },
  "National Advanced Photonics Facility": {
    "kind": "campus",
    "level": "Campus only",
    "zoom": 16,
    "coords": [
      -27.49812,
      153.01115
    ],
    "source": "https://mapcarta.com/W739718855",
    "query": "University of Queensland, St Lucia QLD 4072, Australia"
  },
  "Quantum Cryo Lab": {
    "kind": "campus",
    "level": "Campus only",
    "zoom": 16,
    "coords": [
      -27.68251,
      152.90712
    ],
    "source": "https://mapcarta.com/W835978874",
    "query": "UniSQ Springfield, 37 Sinnathamby Boulevard, Springfield Central QLD 4300, Australia"
  },
  "ANFF NSW – UTS": {
    "kind": "site",
    "level": "Building",
    "zoom": 18,
    "coords": [
      -33.883,
      151.19998
    ],
    "source": "https://mapcarta.com/W337698575"
  },
  "OptoFab Macquarie": {
    "kind": "site",
    "level": "Building",
    "zoom": 18,
    "coords": [
      -33.7765,
      151.11182
    ],
    "source": "https://mapcarta.com/W271661421"
  },
  "OptoFab ANU": {
    "kind": "campus",
    "level": "Campus only",
    "zoom": 16,
    "coords": [
      -35.28132,
      149.11821
    ],
    "source": "https://mapcarta.com/W279984863",
    "query": "Building 160 Research School of Physics ANU Canberra, Australia"
  },
  "ANFF Materials – Newcastle": {
    "kind": "site",
    "level": "Building",
    "zoom": 18,
    "coords": [
      -32.888964,
      151.697566
    ],
    "source": "https://www.openstreetmap.org/way/620237248"
  },
  "ANFF Materials – Wollongong": {
    "kind": "campus",
    "level": "Campus only",
    "zoom": 16,
    "coords": [
      -34.40142,
      150.898734
    ],
    "source": "https://www.openstreetmap.org/way/471313601",
    "query": "AIIM Facility, Building 231, Innovation Campus, Squires Way, North Wollongong NSW 2500, Australia"
  },
  "Materials Characterisation and Fabrication Platform": {
    "kind": "campus",
    "level": "Campus only",
    "zoom": 16,
    "coords": [
      -37.79814,
      144.95932
    ],
    "source": "https://www.openstreetmap.org/relation/15629064",
    "query": "University of Melbourne, Parkville campus, Parkville VIC 3010, Australia"
  },
  "Institute for Frontier Materials": {
    "kind": "campus",
    "level": "Campus only",
    "zoom": 16,
    "coords": [
      -38.19965,
      144.30028
    ],
    "source": "https://mapcarta.com/30007844",
    "query": "Deakin University, 75 Pigdons Road, Waurn Ponds VIC 3216, Australia"
  },
  "Centre for Materials and Surface Science": {
    "kind": "campus",
    "level": "Campus only",
    "zoom": 16,
    "coords": [
      -37.720854,
      145.047572
    ],
    "source": "https://www.openstreetmap.org/way/27877532",
    "query": "La Trobe University, Bundoora VIC 3086, Australia"
  },
  "Biointerface Engineering Hub and Nano Lab": {
    "kind": "campus",
    "level": "Campus only",
    "zoom": 16,
    "coords": [
      -37.821621,
      145.039393
    ],
    "source": "https://www.openstreetmap.org/relation/20514062",
    "query": "Swinburne University of Technology, John Street, Hawthorn VIC 3122, Australia"
  },
  "Biomedical Materials Translational Facility": {
    "kind": "campus",
    "level": "Campus only",
    "zoom": 16,
    "coords": [
      -37.906526,
      145.132604
    ],
    "source": "https://www.openstreetmap.org/way/10670465",
    "query": "CSIRO Clayton Central precinct, Research Way, Clayton VIC 3168, Australia"
  },
  "Monash Centre for Electron Microscopy": {
    "kind": "site",
    "level": "Building",
    "zoom": 18,
    "coords": [
      -37.909719,
      145.130161
    ],
    "source": "https://www.openstreetmap.org/way/11526912"
  },
  "Silanna picoFAB": {
    "kind": "campus",
    "level": "Historic campus",
    "zoom": 16,
    "coords": [
      -34.91898,
      138.60423
    ],
    "source": "https://mapcarta.com/28700748",
    "query": "University of Adelaide North Terrace, Australia"
  },
  "PsiQuantum · Asia-Pacific Test & Validation Lab": {
    "kind": "campus",
    "level": "Campus only",
    "zoom": 16,
    "coords": [
      -27.55322,
      153.05109
    ],
    "source": "https://mapcarta.com/W24853690",
    "query": "Griffith University, Brisbane South campus, 170 Kessels Road, Nathan QLD 4111, Australia"
  },
  "PsiQuantum · Moreton Bay Central": {
    "kind": "area",
    "level": "Petrie area",
    "zoom": 13,
    "coords": [
      -27.26477,
      152.96599
    ],
    "source": "https://mapcarta.com/16652396/Map",
    "query": "Moreton Bay Central Petrie QLD, Australia"
  },
  "SQC · Silicon quantum chip manufacturing": {
    "kind": "campus",
    "level": "Campus only",
    "zoom": 16,
    "coords": [
      -33.91751,
      151.23103
    ],
    "source": "https://mapcarta.com/W173530296",
    "query": "UNSW Sydney, Kensington, NSW, Australia"
  },
  "Diraq · Commercial Quantum Laboratory": {
    "kind": "campus",
    "level": "Campus only",
    "zoom": 16,
    "coords": [
      -33.91751,
      151.23103
    ],
    "source": "https://mapcarta.com/W173530296",
    "query": "UNSW Sydney, Kensington, NSW, Australia"
  },
  "SunDrive Solar · Pilot production facility": {
    "kind": "area",
    "level": "Suburb only",
    "zoom": 13,
    "coords": [
      -34.02224,
      151.18806
    ],
    "source": "https://mapcarta.com/16667552",
    "query": "Kurnell NSW 2231, Australia"
  },
  "Finisar Australia · Wavelength management": {
    "kind": "site",
    "level": "Street address",
    "zoom": 18,
    "coords": [
      -33.915384,
      151.206672
    ],
    "source": "https://suburby.com.au/nsw/rosebery/rosebery-avenue/21"
  },
  "Syenta · Semiconductor cleanroom": {
    "kind": "area",
    "level": "Sydney area",
    "zoom": 11,
    "coords": [
      -33.86,
      151.2111
    ],
    "source": "https://mapcarta.com/Sydney",
    "query": "Sydney, NSW, Australia"
  },
  "SCHOTT MINIFAB · Microfluidics": {
    "kind": "area",
    "level": "Suburb only",
    "zoom": 13,
    "coords": [
      -37.90258,
      145.21831
    ],
    "source": "https://mapcarta.com/16645864",
    "query": "1 Dalmore Drive, Scoresby VIC 3179, Australia"
  },
  "Centre for Quantum Materials and Quantum Technologies": {
    "kind": "campus",
    "level": "City campus",
    "zoom": 16,
    "coords": [
      -34.91898,
      138.60423
    ],
    "source": "https://mapcarta.com/28700748",
    "query": "Physics Building Adelaide University City Campus, Australia"
  },
  "Adelaide Microscopy": {
    "kind": "site",
    "level": "Reception",
    "zoom": 18,
    "coords": [
      -34.91809,
      138.6071
    ],
    "source": "https://mapcarta.com/W153518096"
  },
  "CMCA · FIB Nanofabrication": {
    "kind": "site",
    "level": "Building",
    "zoom": 18,
    "coords": [
      -31.978518,
      115.816877
    ],
    "source": "https://www.openstreetmap.org/way/4995122"
  },
  "COPE · Device Fabrication Cleanroom": {
    "kind": "campus",
    "level": "Campus only",
    "zoom": 16,
    "coords": [
      -27.49812,
      153.01115
    ],
    "source": "https://mapcarta.com/W739718855",
    "query": "UQ Chemistry Building 68 St Lucia QLD, Australia"
  },
  "CMM · Electron Beam Lithography Cleanroom": {
    "kind": "site",
    "level": "Building",
    "zoom": 18,
    "coords": [
      -27.50002,
      153.01377
    ],
    "source": "https://mapcarta.com/W24257798"
  },
  "Electronic Materials Engineering": {
    "kind": "area",
    "level": "Townsville area",
    "zoom": 11,
    "coords": [
      -19.2569,
      146.824
    ],
    "source": "https://mapcarta.com/Townsville",
    "query": "Townsville QLD, Australia"
  },
  "Energy and Resources Institute · Thin Films": {
    "kind": "site",
    "level": "Building",
    "zoom": 18,
    "coords": [
      -12.371322,
      130.866896
    ],
    "source": "https://www.openstreetmap.org/way/545010100"
  },
  "ACROSS · Microfluidic Chip Fabrication": {
    "kind": "campus",
    "level": "Campus only",
    "zoom": 16,
    "coords": [
      -42.90673,
      147.32038
    ],
    "source": "https://mapcarta.com/W23921183",
    "query": "University of Tasmania, Sandy Bay campus, Hobart, TAS, Australia"
  },
  "OPAL · Silicon Irradiation Service": {
    "kind": "site",
    "level": "OPAL reactor",
    "zoom": 18,
    "coords": [
      -34.05125,
      150.97876
    ],
    "source": "https://mapcarta.com/es/W50874685"
  },
  "Quantum Device Packaging Laboratory": {
    "kind": "campus",
    "level": "Lindfield campus",
    "zoom": 16,
    "coords": [
      -33.78341,
      151.15244
    ],
    "source": "https://mapcarta.com/W207270900",
    "query": "CSIRO 36 Bradfield Road Lindfield NSW, Australia"
  },
  "Nanometrology Laboratory": {
    "kind": "site",
    "level": "Laboratory building",
    "zoom": 18,
    "coords": [
      -33.78341,
      151.15244
    ],
    "source": "https://mapcarta.com/W207270900"
  },
  "BRIGHT · Nanoprobe beamline (NANO)": {
    "kind": "site",
    "level": "Building",
    "zoom": 18,
    "coords": [
      -37.914041,
      145.14285
    ],
    "source": "https://www.openstreetmap.org/way/48113624"
  },
  "Advanced Prototype Packaging Facility (APPF)": {
    "kind": "area",
    "level": "Sydney area · multiple sites",
    "zoom": 11,
    "coords": [
      -33.86,
      151.2111
    ],
    "source": "https://mapcarta.com/Sydney",
    "query": "Tech Central Sydney NSW, Australia"
  },
  "HIAF · Space Irradiation Beamline": {
    "kind": "campus",
    "level": "Campus only",
    "zoom": 16,
    "coords": [
      -35.28132,
      149.11821
    ],
    "source": "https://mapcarta.com/W279984863",
    "query": "Heavy Ion Accelerator Facility, 58A Garran Road, Australian National University, Canberra ACT 2600, Australia"
  },
  "Discovery to Device · D2D": {
    "kind": "campus",
    "level": "Campus only",
    "zoom": 16,
    "coords": [
      -37.80608,
      144.96391
    ],
    "source": "https://mapcarta.com/W773893268",
    "query": "RMIT Building 14 Melbourne VIC, Australia"
  },
  "Solar Industrial Research Facility (SIRF) and SPREE labs": {
    "kind": "campus",
    "level": "Campus only",
    "zoom": 16,
    "coords": [
      -33.91751,
      151.23103
    ],
    "source": "https://mapcarta.com/W173530296",
    "query": "UNSW Solar Industrial Research Facility Kensington NSW, Australia"
  },
  "Micro & Nanomechatronic Systems Lab": {
    "kind": "area",
    "level": "Suburb only",
    "zoom": 13,
    "coords": [
      -33.94783,
      151.19906
    ],
    "source": "https://mapcarta.com/16694804",
    "query": "UTS Tech Lab 32-34 Lord Street Botany NSW, Australia"
  },
  "Microstructural Analysis Unit": {
    "kind": "site",
    "level": "Building",
    "zoom": 18,
    "coords": [
      -33.88295,
      151.20102
    ],
    "source": "https://mapcarta.com/W182625644"
  },
  "Solar Cell and Mini-Module Laboratories": {
    "kind": "campus",
    "level": "Campus only",
    "zoom": 16,
    "coords": [
      -35.28132,
      149.11821
    ],
    "source": "https://mapcarta.com/W279984863",
    "query": "Australian National University, School of Engineering, Acton campus, Canberra ACT 2601, Australia"
  },
  "Ion Implantation Lab (iiLab)": {
    "kind": "campus",
    "level": "Campus only",
    "zoom": 16,
    "coords": [
      -35.28132,
      149.11821
    ],
    "source": "https://mapcarta.com/W279984863",
    "query": "Building 60 Garran Road ANU Acton ACT, Australia"
  },
  "Renewable Energy Laboratory": {
    "kind": "site",
    "level": "Building",
    "zoom": 18,
    "coords": [
      -37.908285,
      145.132675
    ],
    "source": "https://www.openstreetmap.org/way/830557318"
  },
  "3D Laser Fabrication Laboratories": {
    "kind": "site",
    "level": "AMDC · one of two buildings",
    "zoom": 18,
    "coords": [
      -37.822822,
      145.03927
    ],
    "source": "https://www.openstreetmap.org/way/279933879"
  },
  "School of Physics Cleanrooms": {
    "kind": "campus",
    "level": "Campus only",
    "zoom": 16,
    "coords": [
      -37.79814,
      144.95932
    ],
    "source": "https://www.openstreetmap.org/relation/15629064",
    "query": "University of Melbourne, Parkville campus, Parkville VIC 3010, Australia"
  },
  "Norseld Photonics · Thin-film cleanroom": {
    "kind": "area",
    "level": "Adelaide area",
    "zoom": 11,
    "coords": [
      -34.9282,
      138.5999
    ],
    "source": "https://mapcarta.com/Adelaide",
    "query": "Adelaide SA, Australia"
  },
  "Kardinia Energy · Printed solar pilot": {
    "kind": "area",
    "level": "Hunter region only",
    "zoom": 8,
    "coords": [
      -32.4456,
      151.3147
    ],
    "source": "https://mapcarta.com/Hunter",
    "query": "Hunter region, NSW, Australia"
  }
}
