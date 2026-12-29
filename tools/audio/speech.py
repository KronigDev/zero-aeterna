"""What the people of every language say, and who says it.

Languages that nobody speaks any more are written in the script of their closest living relative, or in sounds (between slashes).
Gaulish, Germanic and Egyptian lines are reconstructions; for Iberian, which nobody can read, Basque stands in, for Punic Hebrew.
"""
MALE = {"Harry": "SOYHLrjzK2X1ezoPC6cr", "Callum": "N2lVS1w4EtoT3dr4eOWO", "Charlie": "IKne3meq5aSn9XLyUdCD", "George": "JBFqnCBsd6RMkjVDRZzb", "Brian": "nPczCjzI2devNBz1zQrb", "Adam": "pNInz6obpgDQGcFmaJgB", "Bill": "pqHfZKP75CvOlQylNhV4", "Daniel": "onwK4e9ZLuTAKqWW03F9", "Eric": "cjVigY5qzO86Huf0OWal", "Chris": "iP95p4xoKVk53GoZ742B", "Will": "bIHbv24MWmeRgasZH58o", "Liam": "TX3LPaxmHKxFdv7VOQHJ", "Roger": "CwhRBWXzGAHq8TQ4Fs17"}
FEMALE = {"Sarah": "EXAVITQu4vr4xnSDxMaL", "Laura": "FGY2WhTYpPnrIDTdsKH5", "Alice": "Xb7hH8MSUJpSbSDYk0k2", "Matilda": "XrExE9yKIg1WjnnlVkGX", "Jessica": "cgSgspJ2msm6clMCkdW9", "Bella": "hpp4J3VqNfWAUOO0d1Us", "Lily": "pFZP5JQG7iQjIQuC4Bku"}

# How a line is said, by occasion.
TONES = {"select": "[attentive, respectful]", "walk": "[brisk, obedient]", "attack": "[shouting fiercely]", "gather": "[willing]", "build": "[confident]", "repair": "[confident]", "garrison": "[urgent, calling]", "heal": "[gentle, warm]", "trade": "[cheerful]", "treasure": "[excited]"}

# language: code for the model, who speaks, lines by occasion; "a|b" are the forms of a man and a woman.
SPEECH = {
    "greek": {"code": "el", "male": ["George", "Charlie"], "female": ["Alice"], "lines": {
        "select": ["Τί ἐστιν;", "Τί βούλει;", "Ἕτοιμος!|Ἑτοίμη!"], "walk": ["Εἶμι!", "Πορεύομαι.", "Ὡς κελεύεις."], "attack": ["Ἐπ' αὐτούς!", "Εἰς μάχην!", "Ἀλαλά!"], "gather": ["Συλλέξω.", "Πρὸς τὸ ἔργον!"],
        "build": ["Οἰκοδομήσω."], "repair": ["Ἐπισκευάσω."], "garrison": ["Εἴσω!"], "heal": ["Ἰάσομαι."], "trade": ["Πρὸς τὴν ἀγοράν!"], "treasure": ["Θησαυρός!"]},
        "cries": {"athen": ["Ἀθηνᾶ Νίκη!"], "spart": ["Μολὼν λαβέ!"], "mace": ["Μακεδόνες, ἐμπρός!"], "ptol": ["Ζεὺς Ἄμμων!"], "sele": ["Ἀπόλλων!"]}},
    "latin": {"code": "it", "male": ["Harry", "Daniel"], "female": ["Matilda"], "lines": {
        "select": ["Quid est?", "Quid vis?", "Paratus sum!|Parata sum!"], "walk": ["Eo!", "Statim!", "Ut iubes."], "attack": ["Ad arma!", "Impetum!", "Pro Roma!"], "gather": ["Colligam.", "Ad opus!"],
        "build": ["Aedificabo."], "repair": ["Reficiam."], "garrison": ["Intro!"], "heal": ["Sanabo te."], "trade": ["Ad mercatum!"], "treasure": ["Thesaurus!"]}},
    "punic": {"code": "he", "male": ["Eric", "Callum"], "female": ["Sarah"], "lines": {
        "select": ["מה זה?", "מה תחפוץ?", "הנני!"], "walk": ["אלך!", "כדברך.", "מיד!"], "attack": ["למלחמה!", "הכו אותם!", "בעל!"], "gather": ["אאסוף.", "למלאכה!"],
        "build": ["אבנה."], "repair": ["אתקן."], "garrison": ["פנימה!"], "heal": ["ארפא אותך."], "trade": ["אל השוק!"], "treasure": ["אוצר!"]}},
    "gaulish": {"code": "fr", "male": ["Adam", "Chris"], "female": ["Laura"], "lines": {
        "select": ["/ˈpid ˈesti/?", "/ˈsinde ˈimmi/!", "/ˈrigos ˈmon/?"], "walk": ["/ˈaɡu mi/!", "/ˈdiaɡu/!", "/ˈsami ˈtei/."], "attack": ["/ˈkatu/!", "/touˈtatis/!", "/ˈboudi/!"], "gather": ["/ˈberu mi/.", "/ˈwerɡo/!"],
        "build": ["/ˈdubno deˈmu mi/."], "repair": ["/ˈaterextu mi/."], "garrison": ["/ˈen ˈduron/!"], "heal": ["/ˈslanu ˈti/."], "trade": ["/ˈmaɡos/!"], "treasure": ["/ˈarɡanton/!"]}},
    "brythonic": {"code": "cy", "male": ["Roger", "Liam"], "female": ["Lily"], "lines": {
        "select": ["Beth sydd?", "Ie, arglwydd?", "Barod!"], "walk": ["Af i!", "Ar unwaith!", "Fel y mynni."], "attack": ["I'r gad!", "Ymosodwch!", "Taranis!"], "gather": ["Casglaf.", "At y gwaith!"],
        "build": ["Adeiladaf."], "repair": ["Trwsiaf."], "garrison": ["I mewn!"], "heal": ["Iachâf di."], "trade": ["I'r farchnad!"], "treasure": ["Trysor!"]}},
    "iberian": {"code": "eu", "male": ["Will", "Brian"], "female": ["Jessica"], "lines": {
        "select": ["Zer da?", "Bai, jauna?", "Prest nago!"], "walk": ["Banoa!", "Berehala!", "Zuk esan bezala."], "attack": ["Eraso!", "Borrokara!", "Aurrera!"], "gather": ["Bilduko dut.", "Lanera!"],
        "build": ["Eraikiko dut."], "repair": ["Konponduko dut."], "garrison": ["Barrura!"], "heal": ["Sendatuko zaitut."], "trade": ["Azokara!"], "treasure": ["Altxorra!"]}},
    "persian": {"code": "fa", "male": ["Callum", "Bill"], "female": ["Bella"], "lines": {
        "select": ["چیست؟", "فرمان بده.", "آماده‌ام!"], "walk": ["می‌روم!", "به فرمان شما.", "به پیش!"], "attack": ["بتازید!", "به جنگ!", "برای شاهنشاه!"], "gather": ["گرد می‌آورم.", "به کار!"],
        "build": ["می‌سازم."], "repair": ["درستش می‌کنم."], "garrison": ["به درون!"], "heal": ["درمانت می‌کنم."], "trade": ["به بازار!"], "treasure": ["گنج!"]}},
    "sanskrit": {"code": "hi", "male": ["Eric", "George"], "female": ["Sarah"], "lines": {
        "select": ["किम् अस्ति?", "आज्ञापयतु।", "सज्जोऽस्मि!|सज्जास्मि!"], "walk": ["गच्छामि!", "यथा आज्ञा।", "शीघ्रम्!"], "attack": ["आक्रमणम्!", "युद्धाय!", "जयतु मौर्यः!"], "gather": ["सङ्गृह्णामि।", "कार्याय!"],
        "build": ["निर्मामि।"], "repair": ["समादधामि।"], "garrison": ["प्रविशामः!"], "heal": ["चिकित्सामि।"], "trade": ["विपणिं गच्छामि!"], "treasure": ["निधिः!"]}},
    "egyptian": {"code": "ar", "male": ["Brian", "Charlie"], "female": ["Alice"], "lines": {
        "select": ["/ˈmek wi/!", "/ˈiʃu ˈpu/?", "/ˈneb i/?"], "walk": ["/ˈiu i er ˈʃem/!", "/ˈmi ˈwedʒek/.", "/ˈem ˈxax/!"], "attack": ["/er ˈaħa/!", "/ˈħui ˈsen/!", "/aˈmun ˈnaxt/!"], "gather": ["/ˈiu i er ˈinet/.", "/er ˈkat/!"],
        "build": ["/ˈiu i er ˈqed/."], "repair": ["/ˈiu i er seˈmaui/."], "garrison": ["/ˈaq en ˈxenu/!"], "heal": ["/ˈseneb ek/."], "trade": ["/er ˈmeryt/!"], "treasure": ["/ˈnebu/!"]}},
    "germanic": {"code": "is", "male": ["Harry", "Daniel"], "female": ["Laura"], "lines": {
        "select": ["/ˈxwat ˈisti/?", "/ˈjaː ˈdruxtin/?", "/ˈik im ˈɡarwaz/!|/ˈik im ˈɡarwoː/!"], "walk": ["/ˈik ˈɡanɡoː/!", "/ˈsneumoː/!", "/ˈswaː θuː ˈwili/."], "attack": ["/ˈwoːðanaz/!", "/ˈslaxaθ ˈins/!", "/ˈxaðuz/!"], "gather": ["/ˈik ˈlesoː/.", "/toː ˈwerka/!"],
        "build": ["/ˈik ˈtimrijoː/."], "repair": ["/ˈik ˈboːtijoː/."], "garrison": ["/ˈinn/, /ˈinn/!"], "heal": ["/ˈik ˈxailijoː ˈθik/."], "trade": ["/toː ˈkaupa/!"], "treasure": ["/ˈxuzda/!"]}},
    "chinese": {"code": "zh", "male": ["Adam", "Liam"], "female": ["Jessica"], "lines": {
        "select": ["何事？", "在此！", "请吩咐。"], "walk": ["诺！", "遵命！", "即刻前往。"], "attack": ["杀！", "击之！", "为大汉！"], "gather": ["我去采来。", "动手！"],
        "build": ["筑之！"], "repair": ["修之！"], "garrison": ["入城！"], "heal": ["我来医治。"], "trade": ["去市集！"], "treasure": ["宝物！"]}},
}
