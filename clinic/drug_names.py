"""Drug names that the text rules in clean.py cannot reduce to a generic name.

Each key is the name after the rules ran. Written by hand, so a brand that is not here
stays as it is.
"""

GENERIC_NAMES = {
    # Brands: the generic name is not in the text.
    "camila 28 day pack": "norethindrone",
    "errin 28 day pack": "norethindrone",
    "estrostep fe 28 day pack": "ethinyl estradiol / norethindrone",
    "jolivette 28 day pack": "norethindrone",
    "kyleena": "levonorgestrel",
    "levora 0.15/30 28 day pack": "ethinyl estradiol / levonorgestrel",
    "liletta": "levonorgestrel",
    "mirena": "levonorgestrel",
    "natazia 28 day pack": "dienogest / estradiol",
    "norinyl 1+50 28 day pack": "mestranol / norethindrone",
    "nuvaring 0.12/0.015 mg per 24hr 21 day vaginal ring": "ethinyl estradiol / etonogestrel",
    "ortho tri-cyclen 28 day pack": "ethinyl estradiol / norgestimate",
    "pulmozyme (dornase alfa)": "dornase alfa",
    "seasonique 91 day pack": "ethinyl estradiol / levonorgestrel",
    "trinessa 28 day pack": "ethinyl estradiol / norgestimate",
    "verzenio": "abemaciclib",
    "yaz 28 day pack": "drospirenone / ethinyl estradiol",
    # Unusual formats.
    "24hr nicotine transdermal patch": "nicotine",
    "abuse-deterrent 12 hr oxycodone": "oxycodone",
    "acetaminophen/hydrocodone": "acetaminophen / hydrocodone",
    "cyclosporine  modified": "cyclosporine",
    "heparin sodium  porcine": "heparin",
    "hyaluronidase-oysk": "hyaluronidase",
    "insulin human  isophane": "insulin isophane",
    "nitrofurantoin  macrocrystals": "nitrofurantoin",
    "regular insulin  human": "insulin regular",
    # Salts other than hydrochloride. Listed one by one because a general rule would
    # break names such as sodium chloride and ferrous sulfate.
    "amiodarone hydrocholoride": "amiodarone",
    "atropine sulfate": "atropine",
    "chlorpheniramine maleate": "chlorpheniramine",
    "dextromethorphan hydrobromide": "dextromethorphan",
    "doxycycline monohydrate": "doxycycline",
    "doxylamine succinate": "doxylamine",
    "fluticasone propionate": "fluticasone",
    "hydrocodone bitartrate": "hydrocodone",
    "leuprolide acetate": "leuprolide",
    "levothyroxine sodium": "levothyroxine",
    "losartan potassium": "losartan",
    "medroxyprogesterone acetate": "medroxyprogesterone",
    "morphine sulfate": "morphine",
    "naproxen sodium": "naproxen",
    "penicillin v potassium": "penicillin v",
    "rocuronium bromide": "rocuronium",
    "warfarin sodium": "warfarin",
}
