"""Laendergruppeneinteilung (country groups 1-4) used to reduce maintenance paid to relatives abroad.

Source: BMF letter of 2 Dec 2025 (IV C 3 - S 2285/00019/007/068, BStBl 2025 I S. 2039), valid from tax year 2025,
read from https://datenbank.nwb.de/Dokument/1083844/ and cross-checked with the PDF copy of the letter.
2024 is that list with the 16 changes of the letter reversed (the letter names exactly those changes against the
2024 list). 2026 is assumed identical to 2025. 2023 is not built in: pass the group from the BMF list of that year.

Line format: group|German name|English name|aliases (comma separated)|flag. Flag EU marks the countries that carry the
EU-law footnote in the letter (the footnote itself concerns child allowances; the group reduction of maintenance under
par. 33a Abs. 1 EStG is still applied by the administration, but there is doubt about its compatibility with EU law).
"""
import re
import unicodedata

DATA = """
1|Amerikanische Jungferninseln|US Virgin Islands|american virgin islands|
1|Andorra|Andorra||
1|Australien|Australia||
1|Bahamas|Bahamas||
1|Belgien|Belgium||
1|Bermuda|Bermuda||
1|Britische Jungferninseln|British Virgin Islands||
1|Brunei Darussalam|Brunei|brunei darussalam|
1|Dänemark|Denmark||
1|Färöer|Faroe Islands|faroes|
1|Finnland|Finland||
1|Frankreich|France||
1|Gibraltar|Gibraltar||
1|Grönland|Greenland||
1|Guam|Guam||
1|Hongkong|Hong Kong||
1|Insel Man|Isle of Man||
1|Irland|Ireland||
1|Island|Iceland||
1|Israel|Israel||
1|Italien|Italy||
1|Japan|Japan||
1|Kaimaninseln|Cayman Islands||
1|Kanada|Canada||
1|Kanalinseln|Channel Islands|jersey,guernsey|
1|Katar|Qatar||
1|Korea, Republik|South Korea|korea republic,republic of korea|
1|Kuwait|Kuwait||
1|Liechtenstein|Liechtenstein||
1|Luxemburg|Luxembourg||
1|Macau|Macau|macao|
1|Malta|Malta||
1|Monaco|Monaco||
1|Neukaledonien|New Caledonia||
1|Neuseeland|New Zealand||
1|Niederlande, Königreich der|Netherlands|holland,the netherlands|
1|Norwegen|Norway||
1|Österreich|Austria||
1|Palästinensische Gebiete|Palestinian Territories|palestine|
1|San Marino|San Marino||
1|Saudi-Arabien|Saudi Arabia||
1|Schweden|Sweden||
1|Schweiz|Switzerland||
1|Singapur|Singapore||
1|Spanien|Spain||
1|St. Martin (niederländischer Teil)|Sint Maarten|saint martin dutch,st martin dutch|
1|Taiwan|Taiwan||
1|Turks- und Caicosinseln|Turks and Caicos Islands|turks and caicos|
1|Vatikanstadt|Vatican City|vatican,holy see|
1|Vereinigte Arabische Emirate|United Arab Emirates|uae|
1|Vereinigte Staaten|United States|usa,us,united states of america,america|
1|Vereinigtes Königreich|United Kingdom|uk,great britain,britain,england,scotland,wales|
1|Zypern|Cyprus||
2|Amerikanisch-Samoa|American Samoa||
2|Antigua und Barbuda|Antigua and Barbuda|antigua|
2|Aruba|Aruba||
2|Bahrain|Bahrain||
2|Barbados|Barbados||
2|Cookinseln|Cook Islands||
2|Curaçao|Curacao||
2|Estland|Estonia||EU
2|Französisch-Polynesien|French Polynesia||
2|Griechenland|Greece||EU
2|Guyana|Guyana||
2|Kroatien|Croatia||EU
2|Kuba|Cuba||
2|Lettland|Latvia||EU
2|Litauen|Lithuania||EU
2|Nauru|Nauru||
2|Nördliche Marianen|Northern Mariana Islands||
2|Oman|Oman||
2|Panama|Panama||
2|Polen|Poland||EU
2|Portugal|Portugal||EU
2|Puerto Rico|Puerto Rico||
2|Rumänien|Romania||EU
2|Seychellen|Seychelles||
2|Slowakei|Slovakia||EU
2|Slowenien|Slovenia||EU
2|St. Kitts und Nevis|Saint Kitts and Nevis|st kitts and nevis,st kitts|
2|St. Martin (französischer Teil)|Saint Martin (French part)|st martin french,saint martin french|
2|Trinidad und Tobago|Trinidad and Tobago|trinidad|
2|Tschechien|Czech Republic|czechia|EU
2|Ungarn|Hungary||EU
2|Uruguay|Uruguay||
3|Albanien|Albania||
3|Argentinien|Argentina||
3|Armenien|Armenia||
3|Aserbaidschan|Azerbaijan||
3|Belarus|Belarus|byelorussia|
3|Belize|Belize||
3|Bosnien und Herzegowina|Bosnia and Herzegovina|bosnia|
3|Botsuana|Botswana||
3|Brasilien|Brazil||
3|Bulgarien|Bulgaria||EU
3|Chile|Chile||
3|China|China|prc,peoples republic of china|
3|Costa Rica|Costa Rica||
3|Dominica|Dominica||
3|Dominikanische Republik|Dominican Republic||
3|Ecuador|Ecuador||
3|Fidschi|Fiji||
3|Gabun|Gabon||
3|Georgien|Georgia||
3|Grenada|Grenada||
3|Guatemala|Guatemala||
3|Irak|Iraq||
3|Jamaika|Jamaica||
3|Kasachstan|Kazakhstan||
3|Kolumbien|Colombia||
3|Kosovo|Kosovo||
3|Libyen|Libya||
3|Malaysia|Malaysia||
3|Malediven|Maldives||
3|Marshallinseln|Marshall Islands||
3|Mauritius|Mauritius||
3|Mexiko|Mexico||
3|Moldau, Republik|Moldova|moldova republic,republic of moldova|
3|Montenegro|Montenegro||
3|Niue|Niue||
3|Nordmazedonien|North Macedonia|macedonia|
3|Palau|Palau||
3|Paraguay|Paraguay||
3|Peru|Peru||
3|Russische Föderation|Russia|russian federation|
3|Serbien|Serbia||
3|St. Lucia|Saint Lucia|st lucia|
3|St. Vincent und die Grenadinen|Saint Vincent and the Grenadines|st vincent|
3|Südafrika|South Africa||
3|Suriname|Suriname|surinam|
3|Thailand|Thailand||
3|Tonga|Tonga||
3|Türkei|Turkey|turkiye|
3|Turkmenistan|Turkmenistan||
3|Tuvalu|Tuvalu||
4|Afghanistan|Afghanistan||
4|Ägypten|Egypt||
4|Algerien|Algeria||
4|Angola|Angola||
4|Äquatorialguinea|Equatorial Guinea||
4|Äthiopien|Ethiopia||
4|Bangladesch|Bangladesh||
4|Benin|Benin||
4|Bhutan|Bhutan||
4|Bolivien, Plurinationaler Staat|Bolivia||
4|Burkina Faso|Burkina Faso||
4|Burundi|Burundi||
4|Cabo Verde|Cape Verde||
4|Côte d'Ivoire|Ivory Coast|cote d'ivoire|
4|Dschibuti|Djibouti||
4|El Salvador|El Salvador||
4|Eritrea|Eritrea||
4|Eswatini|Eswatini|swaziland|
4|Gambia|Gambia|the gambia|
4|Ghana|Ghana||
4|Guinea|Guinea||
4|Guinea-Bissau|Guinea-Bissau||
4|Haiti|Haiti||
4|Honduras|Honduras||
4|Indien|India||
4|Indonesien|Indonesia||
4|Iran, Islamische Republik|Iran||
4|Jemen|Yemen||
4|Jordanien|Jordan||
4|Kambodscha|Cambodia||
4|Kamerun|Cameroon||
4|Kenia|Kenya||
4|Kirgisistan|Kyrgyzstan|kyrgyz republic|
4|Kiribati|Kiribati||
4|Komoren|Comoros||
4|Kongo|Congo|republic of the congo,congo brazzaville|
4|Kongo, Demokratische Republik|Democratic Republic of the Congo|dr congo,drc,congo kinshasa|
4|Korea, Demokratische Volksrepublik|North Korea|dprk|
4|Laos, Demokratische Volksrepublik|Laos||
4|Lesotho|Lesotho||
4|Libanon|Lebanon||
4|Liberia|Liberia||
4|Madagaskar|Madagascar||
4|Malawi|Malawi||
4|Mali|Mali||
4|Marokko (einschl. Westsahara)|Morocco|western sahara|
4|Mauretanien|Mauritania||
4|Mikronesien, Föderierte Staaten von|Micronesia||
4|Mongolei|Mongolia||
4|Mosambik|Mozambique||
4|Myanmar|Myanmar|burma|
4|Namibia|Namibia||
4|Nepal|Nepal||
4|Nicaragua|Nicaragua||
4|Niger|Niger||
4|Nigeria|Nigeria||
4|Pakistan|Pakistan||
4|Papua Neuguinea|Papua New Guinea|png|
4|Philippinen|Philippines||
4|Ruanda|Rwanda||
4|Salomonen|Solomon Islands||
4|Sambia|Zambia||
4|Samoa|Samoa||
4|São Tomé und Príncipe|Sao Tome and Principe||
4|Senegal|Senegal||
4|Sierra Leone|Sierra Leone||
4|Simbabwe|Zimbabwe||
4|Somalia|Somalia||
4|Sri Lanka|Sri Lanka||
4|Sudan|Sudan||
4|Südsudan|South Sudan||
4|Syrien, Arabische Republik|Syria||
4|Tadschikistan|Tajikistan||
4|Tansania, Vereinigte Republik|Tanzania||
4|Timor-Leste|East Timor|timor leste|
4|Togo|Togo||
4|Tschad|Chad||
4|Tunesien|Tunisia||
4|Uganda|Uganda||
4|Ukraine|Ukraine||
4|Usbekistan|Uzbekistan||
4|Vanuatu|Vanuatu||
4|Venezuela, Bolivarische Republik|Venezuela||
4|Vietnam|Vietnam|viet nam|
4|Zentralafrikanische Republik|Central African Republic||
"""

# Changes of the letter of 2 Dec 2025 against the 2024 list: German name -> group in 2024.
GROUP_2024 = {
    "Amerikanisch-Samoa": 3, "Bahamas": 2, "Brunei Darussalam": 2, "Fidschi": 4, "Guyana": 3, "Irak": 4, "Kuba": 3,
    "Rumänien": 3, "Saudi-Arabien": 2, "Seychellen": 3, "Spanien": 2, "St. Martin (niederländischer Teil)": 2,
    "Suriname": 4, "Tonga": 4, "Turks- und Caicosinseln": 2, "Zypern": 2,
}

SUPPORTED_YEARS = (2024, 2025, 2026)
VERIFIED_YEARS = (2024, 2025)  # 2026 is assumed equal to 2025


def _norm(s):
    s = unicodedata.normalize("NFKD", s.casefold())
    s = "".join(c for c in s if not unicodedata.combining(c))
    return " ".join(re.sub(r"[^a-z0-9]+", " ", s).split())


def _entries():
    out = []
    for line in DATA.strip().splitlines():
        g, de, en, aliases, flag = line.split("|")
        names = {_norm(de), _norm(en)} | {_norm(a) for a in aliases.split(",") if a}
        out.append({"group": int(g), "de": de, "en": en, "names": names, "flag": flag})
    return out


ENTRIES = _entries()


def group_for(entry, year):
    return GROUP_2024.get(entry["de"], entry["group"]) if int(year) == 2024 else entry["group"]


def lookup(country, year):
    """Return (group, 'German (English)', eu_flag) for a country name in German or English. Raises ValueError."""
    if int(year) not in SUPPORTED_YEARS:
        raise ValueError(f"No built-in country list for {year} (built in: {', '.join(map(str, SUPPORTED_YEARS))}). "
                         "Look the country up in the BMF Laendergruppeneinteilung of that year and pass --group 1-4.")
    q = _norm(str(country))
    if not q:
        raise ValueError("Empty country name.")
    exact = [e for e in ENTRIES if q in e["names"]]
    if len(exact) == 1:
        e = exact[0]
    else:
        words = set(q.split())
        part = [e for e in ENTRIES if any(words <= set(n.split()) for n in e["names"])]
        if len(part) == 1:
            e = part[0]
        elif part:
            raise ValueError(f"'{country}' is ambiguous: " + "; ".join(f"{p['de']} ({p['en']})" for p in part[:8])
                             + ". Use the exact name.")
        else:
            raise ValueError(f"Country '{country}' not found in the BMF list. Check the spelling (German or English) "
                             "or look it up in the BMF Laendergruppeneinteilung and pass --group 1-4.")
    return group_for(e, year), f"{e['de']} ({e['en']})", e["flag"] == "EU"
