# Art Paisa cast: artists who ASK, and officials/experts/older artists who ANSWER
S=["#c98d63","#d9a07a","#b8784f","#e2b08b","#c48a64","#a8714c","#e6b896","#b97c56","#d6a079","#9c6644"]
RAW = """
anand|ആനന്ദ്|Anand|M|27|painter, sells online|messy|tshirt|#e76f51|beard|young artist
devika|ദേവിക|Devika|F|24|mural artist|plait|kurta_f|#e9c46a|bindi|young artist
suresh|സുരേഷ്|Suresh|M|48|Kathakali artist|bald|jubba|#ffffff|mustache|veteran artist
gauri|ഗൗരി|Gauri|F|31|Mohiniyattam dancer|bun|kasavu|#f8f3e3|bindi|performer
rafeeq|റഫീഖ്|Rafeeq|M|35|photographer|quiff|tshirt|#264653|beard|freelancer
nimisha|നിമിഷ|Nimisha|F|26|illustrator|bob|hoodie|#9b5de5|glasses|freelancer
kannan|കണ്ണൻ|Kannan|M|58|Theyyam artist|receding|lungi|#d00000|mustache|veteran artist
saranya|ശരണ്യ|Saranya|F|29|singer|long|kurta_f|#f15bb5||performer
jose|ജോസ്|Jose|M|42|sculptor|curly|apron|#8d6e63|beard|craftsman
amina|ആമിന|Amina|F|34|calligraphy artist|hijab|kurta_f|#00bbf9||young artist
vineeth|വിനീത്|Vineeth|M|23|fine arts student|spiky|hoodie|#3a86ff||student
lakshmi|ലക്ഷ്മി|Lakshmi|F|62|handloom weaver|bun|kasavu|#f8f3e3|glasses|veteran artist
babu_p|ബാബു|Babu|M|55|potter|bald|lungi|#b5651d|mustache|craftsman
neha|നേഹ|Neha|F|22|digital artist|ponytail|crop|#ff006e||student
shibu_m|ഷിബു|Shibu|M|39|tabla and mridangam player|wavy|kurta|#ffbe0b|beard|performer
aswathy|അശ്വതി|Aswathy|F|28|theatre actor|wavy|tshirt|#8338ec||performer
musthafa|മുസ്തഫ|Musthafa|M|46|Mappilappattu singer|short|jubba|#ffffff|beard|performer
reena|റീന|Reena|F|37|art teacher|bun|saree|#2a9d8f|glasses,bindi|freelancer
akash|ആകാശ്|Akash|M|30|tattoo artist|spiky|tshirt|#111111|beard|freelancer
parvathy|പാർവതി|Parvathy|F|44|novelist|bob|kurta_f|#6a4c93|glasses|writer
georgekutty|ജോർജ്കുട്ടി|Georgekutty|M|67|old stage painter|bald|shirt_mundu|#f1faee|glasses,mustache|veteran artist
fasna|ഫസ്ന|Fasna|F|25|crochet and craft seller|hijab|kurta_f|#ff8fab||craftsman
rahul_a|രാഹുൽ|Rahul|M|33|filmmaker|quiff|hoodie|#2b2d42|beard|freelancer
indu|ഇന്ദു|Indu|F|52|Kudiyattam artist|bun|kasavu|#f8f3e3|bindi|veteran artist
dr_menon|ഡോ. മേനോൻ|Dr. Menon|M|60|Akademi secretary|receding|shirt_tuck|#f8f9fa|glasses,mustache|official
latha_o|ലത|Latha|F|50|culture department officer|bun|saree|#1d3557|glasses,bindi|official
advocate_rani|റാണി|Rani|F|41|copyright lawyer|bob|blazer|#22223b|glasses|expert
joseph_g|ജോസഫ്|Joseph|M|57|gallery owner|receding|kurta|#d9c89a|beard|gallery
meera_c|മീര|Meera|F|38|art curator|long|blazer|#9d0208|bindi|gallery
sathyan|സത്യൻ|Sathyan|M|64|senior painter, mentor|bald|jubba|#e9edc9|glasses,beard|mentor
haneefa|ഹനീഫ|Haneefa|M|49|CA for artists|short|shirt_tuck|#caf0f8|glasses,mustache|expert
deepthi|ദീപ്തി|Deepthi|F|32|art business coach|ponytail|blazer|#3d405b||expert
krishna_p|കൃഷ്ണ|Krishna|M|45|event organiser|side|shirt|#ff9f1c|mustache|buyer
shabna|ഷബ്ന|Shabna|F|36|interior designer, buys art|hijab|blazer|#2a9d8f||buyer
unnikrishnan|ഉണ്ണികൃഷ്ണൻ|Unnikrishnan|M|70|retired Kathakali guru|bald|jubba|#ffffff|glasses|mentor
anjali_v|അഞ്ജലി|Anjali|F|27|Vishwakarma scheme facilitator|ponytail|kurta_f|#06d6a0|bindi|official
mahesh|മഹേഷ്|Mahesh|M|40|bank officer, artist loans|side|shirt_tuck|#a8dadc|glasses|official
hiba|ഹിബ|Hiba|F|19|first-year fine arts student|hijab|hoodie|#ffafcc||student
aadhi_a|ആദി|Aadhi|M|14|teen who sketches|spiky|school|#ffffff||teen
priya_k|പ്രിയ|Priya|F|30|craft shop owner|curly|apron|#f4a261||buyer
"""
CAST=[]
for i,l in enumerate(RAW.strip().split("\n")):
    p=l.split("|"); CAST.append((p[0],p[1],p[2],p[3],int(p[4]),p[5],S[i%len(S)],p[6],p[7],p[8],[e for e in p[9].split(",") if e],p[10]))
