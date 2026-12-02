import json
import subprocess
from urllib.request import Request, urlopen
from urllib.error import HTTPError

BASE = "https://firestore.googleapis.com/v1/projects/styvoa/databases/(default)/documents"
def request(path, payload, token):
    req = Request(BASE + path, data=json.dumps(payload).encode(), headers={
        "Authorization": "Bearer " + token, "Content-Type": "application/json"})
    with urlopen(req, timeout=120) as response:
        return json.load(response)

def records(collection, fields, token):
    query = {"from": [{"collectionId": collection}],
             "select": {"fields": [{"fieldPath": f} for f in fields]}}
    result = request(":runQuery", {"structuredQuery": query}, token)
    return {d["name"].split("/")[-1]: d for row in result if (d := row.get("document"))}


SOURCE = {
 "IN-IK-20352987": {
  "url": "https://www.ikea.com/in/en/p/lack-coffee-table-black-brown-20352987/",
  "name": "LACK coffee table, black-brown, 90 × 55 cm",
  "description": "LACK Coffee table, black-brown, 90x55 cm. Length: 90 cm. Width: 55 cm.",
  "key_features": "Length: 90 cm\nWidth: 55 cm\nHeight: 45 cm",
  "specifications": "Material: particleboard, fibreboard, paper foil, plastic, paper\nLength: 90 cm\nWidth: 55 cm\nHeight: 45 cm"
 },
 "IN-IK-50602150": {
  "url": "https://www.ikea.com/in/en/p/bengta-block-out-curtain-1-piece-beige-with-heading-tape-50602150/",
  "name": "BENGTA beige block-out curtain, 1 panel, 210 × 250 cm",
  "description": "BENGTA block-out curtain, 1 piece, beige/with heading tape, 210x250 cm. Area: 5.25 m². Length: 250 cm.",
  "key_features": "Area: 5.25 m²\nLength: 250 cm\nWidth: 210 cm",
  "specifications": "Material: polyester, polyurethane\nArea: 5.25 m²\nLength: 250 cm\nWidth: 210 cm\nWeight: 0.67 kg"
 },
 "IN-IK-10602133": {
  "url": "https://www.ikea.com/in/en/p/rundoxel-mirror-white-10602133/",
  "name": "RUNDOXEL white mirror, 30 × 40 cm",
  "description": "RUNDOXEL mirror, white, 30x40 cm. Height: 40 cm. Width: 30 cm.",
  "key_features": "Height: 40 cm\nWidth: 30 cm",
  "specifications": "Material: glass, plastic\nHeight: 40 cm\nWidth: 30 cm"
 },
 "IN-IK-30543005": {
  "url": "https://www.ikea.com/in/en/p/svartpoppel-cushion-cover-off-white-30543005/",
  "name": "SVARTPOPPEL off-white cushion cover, 50 × 50 cm",
  "description": "SVARTPOPPEL cushion cover, off-white, 50x50 cm. Length: 50 cm. Width: 50 cm.",
  "key_features": "Length: 50 cm\nWidth: 50 cm",
  "specifications": "Material: polyester\nLength: 50 cm\nWidth: 50 cm"
 },
 "IN-IK-20628284": {
  "url": "https://www.ikea.com/in/en/p/fridfull-plant-pot-water-hyacinth-20628284/",
  "name": "FRIDFULL water hyacinth plant pot, 19 cm",
  "description": "FRIDFULL plant pot, water hyacinth, 19 cm. Height: 21 cm. Outside diameter: 23 cm.",
  "key_features": "Height: 21 cm\nOutside diameter: 23 cm\nMax. diameter flowerpot: 19 cm",
  "specifications": "Material: water hyacinth, polypropylene, plastic\nHeight: 21 cm\nOutside diameter: 23 cm\nMax. diameter flowerpot: 19 cm\nInside diameter: 21 cm"
 },
 "IN-IK-60483873": {
  "url": "https://www.ikea.com/in/en/p/baggebo-shelving-unit-metal-white-60483873/",
  "name": "BAGGEBO white metal shelving unit, 60 × 25 × 116 cm",
  "description": "BAGGEBO shelving unit, metal/white, 60x25x116 cm. Width: 60 cm. Height: 116 cm.",
  "key_features": "Width: 60 cm\nHeight: 116 cm\nDepth: 25 cm",
  "specifications": "Material: steel, polyester, polypropylene, plastic\nWidth: 60 cm\nHeight: 116 cm\nDepth: 25 cm\nMax. load/shelf: 12 kg"
 },
 "IN-IK-00411997": {
  "url": "https://www.ikea.com/in/en/p/gladom-tray-table-black-00411997/",
  "name": "GLADOM tray table, black, 45 × 53 cm",
  "description": "GLADOM tray table, black, 45x53 cm. Height: 53 cm. Diameter: 45 cm.",
  "key_features": "Height: 53 cm\nDiameter: 45 cm\nMax. load: 10 kg",
  "specifications": "Material: steel, polyester\nHeight: 53 cm\nDiameter: 45 cm\nMax. load: 10 kg"
 },
 "IN-IK-30437811": {
  "url": "https://www.ikea.com/in/en/p/barlast-floor-lamp-black-white-30437811/",
  "name": "BARLAST floor lamp, black/white, 150 cm",
  "description": "BARLAST floor lamp, black/white, 150 cm. Height: 150 cm. Base diameter: 34 cm.",
  "key_features": "Height: 150 cm\nBase diameter: 34 cm\nShade diameter: 30 cm",
  "specifications": "Material: steel, polypropylene, plastic\nHeight: 150 cm\nBase diameter: 34 cm\nShade diameter: 30 cm\nCord length: 100 cm"
 },
 "IN-IK-50539074": {
  "url": "https://www.ikea.com/in/en/p/rosenmandel-room-darkening-curtains-1-pair-yellow-beige-with-heading-tape-50539074/",
  "name": "ROSENMANDEL yellow-beige room-darkening curtains, 1 pair, 135 × 250 cm",
  "description": "ROSENMANDEL room darkening curtains, 1 pair, yellow-beige/with heading tape, 135x250 cm. Length: 250 cm. Width: 135 cm.",
  "key_features": "Length: 250 cm\nWidth: 135 cm\nArea: 3.38 m²",
  "specifications": "Material: polyester, polyurethane\nLength: 250 cm\nWidth: 135 cm\nArea: 3.38 m²"
 },
 "IN-IK-20551048": {
  "url": "https://www.ikea.com/in/en/p/liljetraed-mirror-black-20551048/",
  "name": "LILJETRÄD black mirror, 30 × 115 cm",
  "description": "LILJETRÄD mirror, black, 30x115 cm. Height: 115 cm. Width: 30 cm.",
  "key_features": "Height: 115 cm\nWidth: 30 cm",
  "specifications": "Material: polystyrene, plastic, glass\nHeight: 115 cm\nWidth: 30 cm"
 },
 "IN-IK-00598749": {
  "url": "https://www.ikea.com/in/en/p/gurli-cushion-cover-green-00598749/",
  "name": "GURLI green cushion cover, 50 × 50 cm",
  "description": "GURLI cushion cover, green, 50x50 cm. Length: 50 cm. Width: 50 cm.",
  "key_features": "Length: 50 cm\nWidth: 50 cm",
  "specifications": "Material: cotton\nLength: 50 cm\nWidth: 50 cm"
 },
 "IN-IK-00516409": {
  "url": "https://www.ikea.com/in/en/p/klynnon-plant-pot-handmade-bamboo-00516409/",
  "name": "KLYNNON handmade bamboo plant pot, 12 cm",
  "description": "KLYNNON plant pot, handmade bamboo, 12 cm. Height: 13 cm. Outside diameter: 15 cm.",
  "key_features": "Height: 13 cm\nOutside diameter: 15 cm\nMax. diameter flowerpot: 12 cm",
  "specifications": "Material: bamboo, plastic\nHeight: 13 cm\nOutside diameter: 15 cm\nMax. diameter flowerpot: 12 cm"
 },
 "IN-IK-20351884": {
  "url": "https://www.ikea.com/in/en/p/kallax-shelving-unit-white-20351884/",
  "name": "KALLAX white shelving unit, 77 × 147 cm",
  "description": "KALLAX shelving unit, white, 77x147 cm. Width: 76.5 cm. Depth: 39 cm.",
  "key_features": "Width: 76.5 cm\nDepth: 39 cm\nHeight: 146.5 cm",
  "specifications": "Material: particleboard, fibreboard, paper foil, paper, plastic\nWidth: 76.5 cm\nDepth: 39 cm\nHeight: 146.5 cm\nMax. load/shelf: 13 kg"
 },
 "IN-IK-10604349": {
  "url": "https://www.ikea.com/in/en/p/vittsjoe-nest-of-tables-set-of-2-light-beige-glass-10604349/",
  "name": "VITTSJÖ nest of tables, set of 2, light beige/glass, 90 × 50 cm",
  "description": "VITTSJÖ nest of tables, set of 2, light beige/glass, 90x50 cm. Max. length: 90 cm. Width: 50 cm.",
  "key_features": "Max. length: 90 cm\nWidth: 50 cm\nHeight: 50 cm",
  "specifications": "Material: glass, tempered glass, steel, polyester, particleboard, paper foil, plastic\nMax. length: 90 cm\nWidth: 50 cm\nHeight: 50 cm\nMax. load: 10 kg"
 },
 "IN-IK-60563577": {
  "url": "https://www.ikea.com/in/en/p/roedflik-floor-reading-lamp-grey-green-60563577/",
  "name": "RÖDFLIK floor reading lamp, grey-green",
  "description": "RÖDFLIK floor/reading lamp, grey-green. Base diameter: 25 cm. Cord length: 1.8 m.",
  "key_features": "Base diameter: 25 cm\nCord length: 1.8 m\nHeight: 140 cm",
  "specifications": "Material: steel, plastic\nBase diameter: 25 cm\nCord length: 1.8 m\nHeight: 140 cm\nShade diameter: 16 cm\nWidth: 40 cm"
 },
 "IN-IK-40491039": {
  "url": "https://www.ikea.com/in/en/p/silverloenn-sheer-curtains-1-pair-white-with-heading-tape-40491039/",
  "name": "SILVERLÖNN white sheer curtains, 1 pair, 145 × 250 cm",
  "description": "SILVERLÖNN sheer curtains, 1 pair, white/with heading tape, 145x250 cm. Length: 250 cm. Width: 145 cm.",
  "key_features": "Length: 250 cm\nWidth: 145 cm\nArea: 3.63 m²",
  "specifications": "Material: cotton\nLength: 250 cm\nWidth: 145 cm\nArea: 3.63 m²"
 },
 "IN-IK-30591586": {
  "url": "https://www.ikea.com/in/en/p/stockholm-mirror-oak-veneer-30591586/",
  "name": "STOCKHOLM oak veneer mirror, 60 cm",
  "description": "STOCKHOLM mirror, oak veneer, 60 cm. Depth: 10 cm. Diameter: 60 cm.",
  "key_features": "Depth: 10 cm\nDiameter: 60 cm",
  "specifications": "Material: oak veneer, glass, plastic\nDepth: 10 cm\nDiameter: 60 cm"
 },
 "IN-IK-30416743": {
  "url": "https://www.ikea.com/in/en/p/leikny-cushion-cover-black-multicolour-30416743/",
  "name": "LEIKNY black multicolour cushion cover, 50 × 50 cm",
  "description": "LEIKNY cushion cover, black/multicolour, 50x50 cm. Length: 50 cm. Width: 50 cm.",
  "key_features": "Length: 50 cm\nWidth: 50 cm",
  "specifications": "Material: cotton\nLength: 50 cm\nWidth: 50 cm"
 },
 "IN-IK-00608404": {
  "url": "https://www.ikea.com/in/en/p/fejka-artificial-potted-plant-in-outdoor-hanging-monstera-00608404/",
  "name": "FEJKA artificial hanging Monstera, 9 cm pot",
  "description": "FEJKA artificial potted plant, in/outdoor hanging/Monstera, 9 cm. Diameter of plant pot: 9 cm. Height of plant: 63 cm.",
  "key_features": "Diameter of plant pot: 9 cm\nHeight of plant: 63 cm",
  "specifications": "Material: polyethylene, plastic, polypropylene\nDiameter of plant pot: 9 cm\nHeight of plant: 63 cm"
 },
 "IN-IK-00417579": {
  "url": "https://www.ikea.com/in/en/p/varby-corner-shelf-unit-medium-brown-00417579/",
  "name": "VARBY medium-brown corner shelf, 53 × 155 cm",
  "description": "VARBY Corner shelf unit, medium brown, 53x155 cm. Width: 53 cm. Depth: 53 cm.",
  "key_features": "Width: 53 cm\nDepth: 53 cm\nHeight: 155 cm",
  "specifications": "Material: particleboard, plastic, polypropylene\nWidth: 53 cm\nDepth: 53 cm\nHeight: 155 cm"
 },
 "IN-IK-70480402": {
  "url": "https://www.ikea.com/in/en/p/kvistbro-storage-table-black-70480402/",
  "name": "KVISTBRO storage table, black, 44 cm",
  "description": "KVISTBRO storage table, black, 44 cm. Height: 42 cm. Diameter: 44 cm.",
  "key_features": "Height: 42 cm\nDiameter: 44 cm\nMax. load: 10 kg",
  "specifications": "Material: fibreboard, steel, polyester\nHeight: 42 cm\nDiameter: 44 cm\nMax. load: 10 kg"
 },
 "IN-IK-20405047": {
  "url": "https://www.ikea.com/in/en/p/lauters-floor-lamp-ash-white-20405047/",
  "name": "LAUTERS floor lamp, ash/white",
  "description": "LAUTERS floor lamp, ash/white. Shade width: 37 cm. Min. height: 119 cm.",
  "key_features": "Shade width: 37 cm\nMin. height: 119 cm\nMax. height: 151 cm",
  "specifications": "Material: solid ash, polyester, polypropylene, plastic\nShade width: 37 cm\nMin. height: 119 cm\nMax. height: 151 cm\nBase diameter: 62 cm\nCord length: 350.0 cm"
 },
 "IN-IK-70171927": {
  "url": "https://www.ikea.com/in/en/p/lill-net-curtains-1-pair-white-with-rod-pocket-70171927/",
  "name": "LILL white net curtains with rod pocket, 1 pair, 280 × 250 cm",
  "description": "LILL net curtains, 1 pair, white/with rod pocket, 280x250 cm. Length: 250 cm. Width: 280 cm.",
  "key_features": "Length: 250 cm\nWidth: 280 cm\nWeight: 0.40 kg",
  "specifications": "Material: polyester\nLength: 250 cm\nWidth: 280 cm\nWeight: 0.40 kg\nArea: 7.00 m²"
 },
 "IN-IK-70649788": {
  "url": "https://www.ikea.com/in/en/p/silvernaebb-wall-decoration-70649788/",
  "name": "SILVERNÄBB wall decoration, 72 × 57 cm",
  "description": "SILVERNÄBB wall decoration, 72x57 cm. Length: 72 cm. Width: 57 cm.",
  "key_features": "Length: 72 cm\nWidth: 57 cm\nHeight: 1.7 cm",
  "specifications": "Material: steel, polyester\nLength: 72 cm\nWidth: 57 cm\nHeight: 1.7 cm"
 },
 "IN-IK-90582334": {
  "url": "https://www.ikea.com/in/en/p/vildpersilja-cushion-cover-white-multicolour-floral-pattern-90582334/",
  "name": "VILDPERSILJA floral cushion cover, 50 × 50 cm",
  "description": "VILDPERSILJA cushion cover, white multicolour/floral pattern, 50x50 cm. Length: 50 cm. Width: 50 cm.",
  "key_features": "Length: 50 cm\nWidth: 50 cm",
  "specifications": "Material: cotton, linen\nLength: 50 cm\nWidth: 50 cm"
 },
 "IN-IK-30617765": {
  "url": "https://www.ikea.com/in/en/p/fejka-artificial-potted-plant-in-outdoor-bouganvilla-pink-30617765/",
  "name": "FEJKA artificial pink bougainvillea, 12 cm pot",
  "description": "FEJKA artificial potted plant, in/outdoor/Bouganvilla pink, 12 cm. Diameter of plant pot: 12 cm.",
  "key_features": "Diameter of plant pot: 12 cm",
  "specifications": "Material: polyester, polyethylene, plastic, steel, polypropylene\nDiameter of plant pot: 12 cm"
 },
 "IN-IK-70533491": {
  "url": "https://www.ikea.com/in/en/p/ekenaeset-armchair-kilanda-light-beige-70533491/",
  "name": "EKENÄSET armchair, Kilanda light beige",
  "description": "EKENÄSET armchair, Kilanda light beige. Height backrest: 46 cm. Width: 64 cm.",
  "key_features": "Height backrest: 46 cm\nWidth: 64 cm\nDepth: 78 cm",
  "specifications": "Material: polyester, solid wood, steel, polyurethane\nHeight backrest: 46 cm\nWidth: 64 cm\nDepth: 78 cm\nHeight: 76 cm\nFree height under furniture: 22 cm\nArmrest height: 63 cm\nSeat width: 56 cm\nSeat depth: 50 cm\nSeat height: 45 cm"
 },
 "IN-IK-80573580": {
  "url": "https://www.ikea.com/in/en/p/storsegel-table-lamp-ash-white-80573580/",
  "name": "STORSEGEL table lamp, ash/white",
  "description": "STORSEGEL table lamp, ash/white. Diameter: 18 cm. Height: 30 cm.",
  "key_features": "Diameter: 18 cm\nHeight: 30 cm",
  "specifications": "Material: polyester, polystyrene, plastic, solid ash, polycarbonate\nDiameter: 18 cm\nHeight: 30 cm"
 },
 "IN-IK-40482011": {
  "url": "https://www.ikea.com/in/en/p/klibbarv-curtains-1-pair-white-printed-with-tab-top-40482011/",
  "name": "KLIBBARV printed white tab-top curtains, 1 pair, 150 × 150 cm",
  "description": "KLIBBARV curtains, 1 pair, white printed/with tab top, 150x150 cm. Length: 150 cm. Width: 150 cm.",
  "key_features": "Length: 150 cm\nWidth: 150 cm\nWeight: 1.19 kg",
  "specifications": "Material: cotton\nLength: 150 cm\nWidth: 150 cm\nWeight: 1.19 kg\nArea: 2.18 m²"
 },
 "IN-IK-50649789": {
  "url": "https://www.ikea.com/in/en/p/roedsiska-wall-decoration-50649789/",
  "name": "RÖDSISKA wall decoration, 81 × 26 cm",
  "description": "RÖDSISKA wall decoration, 81x26 cm. Length: 81 cm. Width: 26 cm.",
  "key_features": "Length: 81 cm\nWidth: 26 cm\nHeight: 1.4 cm",
  "specifications": "Material: steel, polyester\nLength: 81 cm\nWidth: 26 cm\nHeight: 1.4 cm"
 },
 "IN-IK-80338578": {
  "url": "https://www.ikea.com/in/en/p/viljestark-vase-clear-glass-80338578/",
  "name": "VILJESTARK clear glass vase, 17 cm",
  "description": "VILJESTARK vase, clear glass, 17 cm. Height: 17 cm. Diameter: 9.5 cm.",
  "key_features": "Height: 17 cm\nDiameter: 9.5 cm",
  "specifications": "Material: glass\nHeight: 17 cm\nDiameter: 9.5 cm"
 },
 "IN-IK-50359845": {
  "url": "https://www.ikea.com/in/en/p/strandmon-wing-chair-djuparp-dark-green-50359845/",
  "name": "STRANDMON wing chair, Djuparp dark green",
  "description": "STRANDMON Wing chair, Djuparp dark green. Width: 82 cm. Depth: 96 cm.",
  "key_features": "Width: 82 cm\nDepth: 96 cm\nHeight: 101 cm",
  "specifications": "Material: plywood, particleboard, solid wood, polyurethane, polyester\nWidth: 82 cm\nDepth: 96 cm\nHeight: 101 cm\nSeat width: 49 cm\nSeat depth: 54 cm\nSeat height: 45 cm"
 },
 "IN-IK-70464280": {
  "url": "https://www.ikea.com/in/en/p/solklint-table-lamp-brass-grey-clear-glass-70464280/",
  "name": "SOLKLINT table lamp, brass/grey glass, 28 cm",
  "description": "SOLKLINT table lamp, brass/grey clear glass, 28 cm. Shade width: 16 cm. Base diameter: 14 cm.",
  "key_features": "Shade width: 16 cm\nBase diameter: 14 cm\nCord length: 200 cm",
  "specifications": "Material: polycarbonate, plastic, steel, glass\nShade width: 16 cm\nBase diameter: 14 cm\nCord length: 200 cm\nTotal height: 28 cm"
 },
 "IN-IK-70618541": {
  "url": "https://www.ikea.com/in/en/p/onsevig-rug-low-pile-multicolour-70618541/",
  "name": "ONSEVIG multicolour low-pile rug, 160 × 235 cm",
  "description": "ONSEVIG rug, low pile, multicolour, 160x235 cm. Length: 235 cm. Width: 160 cm.",
  "key_features": "Length: 235 cm\nWidth: 160 cm\nThickness: 15 mm",
  "specifications": "Material: polypropylene\nLength: 235 cm\nWidth: 160 cm\nThickness: 15 mm\nArea: 3.76 m²"
 },
 "IN-IK-00370402": {
  "url": "https://www.ikea.com/in/en/p/silverhoejden-frame-gold-colour-00370402/",
  "name": "SILVERHÖJDEN gold-colour frame, 30 × 40 cm",
  "description": "SILVERHÖJDEN frame, gold-colour, 30x40 cm. Picture without mount, width: 30 cm. Picture without mount, height: 40 cm.",
  "key_features": "Picture without mount, width: 30 cm\nPicture without mount, height: 40 cm\nPicture with mount, width: 21 cm",
  "specifications": "Material: paper, fibreboard, paper foil, polystyrene, plastic\nPicture without mount, width: 30 cm\nPicture without mount, height: 40 cm\nPicture with mount, width: 21 cm\nPicture with mount, height: 30 cm\nMount opening, width: 20 cm\nMount opening, height: 29 cm\nFrame width: 33 cm\nFrame height: 43 cm\nFrame, depth: 2 cm"
 },
 "IN-IK-30644009": {
  "url": "https://www.ikea.com/in/en/p/aromatisk-vase-gold-colour-30644009/",
  "name": "AROMATISK gold-colour vase, 28 cm",
  "description": "AROMATISK vase, gold-colour, 28 cm. Diameter: 12.5 cm. Height: 28 cm.",
  "key_features": "Diameter: 12.5 cm\nHeight: 28 cm",
  "specifications": "Material: aluminium, plastic\nDiameter: 12.5 cm\nHeight: 28 cm"
 },
 "IN-IK-70535895": {
  "url": "https://www.ikea.com/in/en/p/arsunda-armchair-knisa-light-grey-70535895/",
  "name": "ÅRSUNDA armchair, Knisa light grey",
  "description": "ÅRSUNDA armchair, Knisa light grey. Depth: 72.3 cm. Height: 99.6 cm.",
  "key_features": "Depth: 72.3 cm\nHeight: 99.6 cm\nSeat depth: 43 cm",
  "specifications": "Material: polyester, birch veneer, steel\nDepth: 72.3 cm\nHeight: 99.6 cm\nSeat depth: 43 cm\nSeat height: 36 cm\nSeat width: 53 cm\nWidth: 66.2 cm"
 },
 "IN-IK-10608088": {
  "url": "https://www.ikea.com/in/en/p/aerende-rug-high-pile-grey-10608088/",
  "name": "ÄRENDE grey high-pile rug, 120 × 180 cm",
  "description": "ÄRENDE rug, high pile, grey, 120x180 cm. Length: 180 cm. Width: 120 cm.",
  "key_features": "Length: 180 cm\nWidth: 120 cm\nArea: 2.16 m²",
  "specifications": "Material: polypropylene, rubber\nLength: 180 cm\nWidth: 120 cm\nArea: 2.16 m²\nPile length: 30 mm\nSurface density: 1600 g/m²"
 },
 "IN-IK-50553710": {
  "url": "https://www.ikea.com/in/en/p/roedalm-frame-for-9-pictures-black-50553710/",
  "name": "RÖDALM black frame for 9 pictures, 46 × 61 cm",
  "description": "RÖDALM frame for 9 pictures, black, 46x61 cm. Picture without mount, width: 46 cm. Picture without mount, height: 61 cm.",
  "key_features": "Picture without mount, width: 46 cm\nPicture without mount, height: 61 cm\nPicture with mount, width: 10 cm",
  "specifications": "Material: paper, fibreboard, paper foil, polystyrene, plastic\nPicture without mount, width: 46 cm\nPicture without mount, height: 61 cm\nPicture with mount, width: 10 cm\nPicture with mount, height: 15 cm\nMount opening, width: 90 cm\nMount opening, height: 14 cm\nFrame width: 48 cm\nFrame height: 63 cm\nFrame, depth: 3 cm"
 },
 "IN-IK-20594849": {
  "url": "https://www.ikea.com/in/en/p/strandad-table-lamp-white-black-20594849/",
  "name": "STRANDAD table lamp, white/black, 29 cm",
  "description": "STRANDAD table lamp, white/black, 29 cm. Diameter: 15 cm. Total height: 29 cm.",
  "key_features": "Diameter: 15 cm\nTotal height: 29 cm",
  "specifications": "Material: paper, steel\nDiameter: 15 cm\nTotal height: 29 cm"
 },
 "IN-IK-00456759": {
  "url": "https://www.ikea.com/in/en/p/tiphede-rug-flatwoven-natural-black-00456759/",
  "name": "TIPHEDE flatwoven rug, natural/black, 120 × 180 cm",
  "description": "TIPHEDE rug, flatwoven, natural/black, 120x180 cm. Length: 180 cm. Width: 120 cm.",
  "key_features": "Length: 180 cm\nWidth: 120 cm\nThickness: 2 mm",
  "specifications": "Material: cotton\nLength: 180 cm\nWidth: 120 cm\nThickness: 2 mm\nArea: 2.16 m²\nSurface density: 700 g/m²"
 },
 "IN-IK-70404922": {
  "url": "https://www.ikea.com/in/en/p/naevlinge-led-work-lamp-white-70404922/",
  "name": "NÄVLINGE LED work lamp, white",
  "description": "NÄVLINGE LED work lamp, white. Luminous flux: 220 lm. Length: 66 cm.",
  "key_features": "Luminous flux: 220 lm\nLength: 66 cm\nHeight: 52 cm",
  "specifications": "Material: polycarbonate, plastic, steel\nLuminous flux: 220 lm\nLength: 66 cm\nHeight: 52 cm\nBase diameter: 12 cm\nShade diameter: 5 cm\nCord length: 2.0 m\nPower: 1.9 W\nEstimated lifetime: 25000 hr"
 },
 "IN-IK-50511287": {
  "url": "https://www.ikea.com/in/en/p/lohals-rug-flatwoven-natural-50511287/",
  "name": "LOHALS natural flatwoven rug, 133 × 195 cm",
  "description": "LOHALS rug, flatwoven, natural, 133x195 cm. Width: 133 cm. Length: 195 cm.",
  "key_features": "Width: 133 cm\nLength: 195 cm\nArea: 2.60 m²",
  "specifications": "Material: jute\nWidth: 133 cm\nLength: 195 cm\nArea: 2.60 m²\nSurface density: 3200 g/m²\nThickness: 14 mm"
 },
 "IN-IK-80581919": {
  "url": "https://www.ikea.com/in/en/p/dyvlinge-swivel-easy-chair-kelinge-orange-80581919/",
  "name": "DYVLINGE swivel easy chair, Kelinge orange",
  "description": "DYVLINGE swivel easy chair, Kelinge orange. Depth: 75 cm. Height: 68 cm.",
  "key_features": "Depth: 75 cm\nHeight: 68 cm\nSeat depth: 47 cm",
  "specifications": "Material: steel, polyester, polyurethane, polypropylene\nDepth: 75 cm\nHeight: 68 cm\nSeat depth: 47 cm\nSeat height: 43 cm\nSeat width: 63 cm\nWidth: 63 cm"
 },
 "IN-IK-40597781": {
  "url": "https://www.ikea.com/in/en/p/tvamastad-led-portable-lamp-battery-operated-brass-opal-white-glass-40597781/",
  "name": "TVÅMASTAD portable LED lamp, brass and opal glass, battery-operated",
  "description": "TVÅMASTAD LED portable lamp, battery-operated brass/opal white glass. Luminous flux: 55 lm. Height: 32 cm.",
  "key_features": "Luminous flux: 55 lm\nHeight: 32 cm\nColour Temperature: 2700 K",
  "specifications": "Material: glass, steel\nLuminous flux: 55 lm\nHeight: 32 cm\nColour Temperature: 2700 K\nEstimated lifetime: 25000 hr\nPower: 4 W"
 },
 "IN-IK-00203564": {
  "url": "https://www.ikea.com/in/en/p/morum-rug-flatwoven-in-outdoor-beige-00203564/",
  "name": "MORUM beige indoor/outdoor flatwoven rug, 160 × 230 cm",
  "description": "MORUM Rug flatwoven, in/outdoor, beige, 160x230 cm. Length: 230 cm. Width: 160 cm.",
  "key_features": "Length: 230 cm\nWidth: 160 cm\nArea: 3.68 m²",
  "specifications": "Material: polypropylene, rubber\nLength: 230 cm\nWidth: 160 cm\nArea: 3.68 m²\nThickness: 5 mm"
 },
 "IN-IK-50409893": {
  "url": "https://www.ikea.com/in/en/p/brimnes-tv-bench-white-50409893/",
  "name": "BRIMNES TV bench, white, 180 × 41 × 53 cm",
  "description": "BRIMNES TV bench, white, 180x41x53 cm. Width: 180 cm. Depth: 41 cm.",
  "key_features": "Width: 180 cm\nDepth: 41 cm\nHeight: 53 cm",
  "specifications": "Material: particleboard, paper foil, plastic, fibreboard, tempered glass\nWidth: 180 cm\nDepth: 41 cm\nHeight: 53 cm\nMax. load: 30 kg"
 },
 "IN-IK-00217151": {
  "url": "https://www.ikea.com/in/en/p/raecka-curtain-rod-black-00217151/",
  "name": "RÄCKA extendable black curtain rod, 120–210 cm",
  "description": "RÄCKA curtain rod, black, 120-210 cm. Min. length: 120 cm. Max. length: 210 cm.",
  "key_features": "Min. length: 120 cm\nMax. length: 210 cm\nDiameter: 19 mm",
  "specifications": "Material: steel, polyester, polypropylene, plastic\nMin. length: 120 cm\nMax. length: 210 cm\nDiameter: 19 mm\nMax. load: 5 kg"
 },
 "IN-IK-50483878": {
  "url": "https://www.ikea.com/in/en/p/baggebo-tv-bench-metal-white-50483878/",
  "name": "BAGGEBO TV bench, metal/white, 90 × 35 × 40 cm",
  "description": "BAGGEBO TV bench, metal/white, 90x35x40 cm. Max. load on top panel: 20 kg. Width: 90 cm.",
  "key_features": "Max. load on top panel: 20 kg\nWidth: 90 cm\nDepth: 35 cm",
  "specifications": "Material: steel, polyester, polypropylene, plastic\nMax. load on top panel: 20 kg\nWidth: 90 cm\nDepth: 35 cm\nHeight: 40 cm\nMax. load/shelf: 20 kg"
 },
 "IN-IK-10629161": {
  "url": "https://www.ikea.com/in/en/p/stoense-rug-low-pile-pale-green-10629161/",
  "name": "STOENSE pale green low-pile rug, 200 × 300 cm",
  "description": "STOENSE rug, low pile, pale green, 200x300 cm. Length: 300 cm. Width: 200 cm.",
  "key_features": "Length: 300 cm\nWidth: 200 cm\nArea: 6.00 m²",
  "specifications": "Material: polypropylene, rubber\nLength: 300 cm\nWidth: 200 cm\nArea: 6.00 m²\nThickness: 18 mm"
 },
 "IN-IK-10491719": {
  "url": "https://www.ikea.com/in/en/p/vihals-sideboard-white-10491719/",
  "name": "VIHALS sideboard, white, 140 × 37 × 75 cm",
  "description": "VIHALS sideboard, white, 140x37x75 cm. Depth: 37 cm. Height: 75 cm.",
  "key_features": "Depth: 37 cm\nHeight: 75 cm\nWidth: 140 cm",
  "specifications": "Material: particleboard, paper foil, plastic, fibreboard\nDepth: 37 cm\nHeight: 75 cm\nWidth: 140 cm\nMax. load/shelf: 18 kg\nWidth of drawer (inside)62 cm\nDepth of drawer (inside)30 cm"
 },
 "IN-IK-90568724": {
  "url": "https://www.ikea.com/in/en/p/skruvby-sideboard-white-90568724/",
  "name": "SKRUVBY sideboard, white, 120 × 38 × 90 cm",
  "description": "SKRUVBY sideboard, white, 120x38x90 cm. Depth: 37.5 cm. Height: 89.9 cm.",
  "key_features": "Depth: 37.5 cm\nHeight: 89.9 cm\nWidth: 120.1 cm",
  "specifications": "Material: particleboard, paper foil, plastic, fibreboard\nDepth: 37.5 cm\nHeight: 89.9 cm\nWidth: 120.1 cm\nMax. load/shelf: 13 kg\nMax. load/drawer: 9 kg\nWidth of drawer (inside)41 cm\nDepth of drawer (inside)30 cm"
 },
 "IN-IK-00553618": {
  "url": "https://www.ikea.com/in/en/p/baggebo-sideboard-white-00553618/",
  "name": "BAGGEBO sideboard, white, 78 × 92 cm",
  "description": "BAGGEBO sideboard, white, 78x92 cm. Depth: 30 cm. Height: 92 cm.",
  "key_features": "Depth: 30 cm\nHeight: 92 cm\nWidth: 78 cm",
  "specifications": "Material: particleboard, paper foil, plastic, fibreboard\nDepth: 30 cm\nHeight: 92 cm\nWidth: 78 cm\nMax. load/shelf: 6 kg\nMax. load/drawer: 2 kg\nWidth of drawer (inside)39.5 cm\nDepth of drawer (inside)26.5 cm"
 },
 "IN-XMAS-TREE-150": {
  "url": "https://www.ikea.com/in/en/p/vinterfint-artificial-christmas-tree-in-outdoor-green-70641711/",
  "name": "Green artificial Christmas tree, 150 cm",
  "description": "VINTERFINT artificial Christmas tree, in/outdoor green, 150 cm. Height: 150 cm. Diameter: 68 cm.",
  "key_features": "Height: 150 cm\nDiameter: 68 cm",
  "specifications": "Material: polyethylene, plastic, polypropylene, steel\nHeight: 150 cm\nDiameter: 68 cm"
 },
 "IN-XMAS-PAPER-ORNAMENTS-6": {
  "url": "https://www.ikea.com/in/en/p/vinterfint-tree-ornament-set-of-6-paper-striped-mixed-colours-10637095/",
  "name": "Striped paper Christmas tree ornaments, set of 6",
  "description": "VINTERFINT tree ornament set of 6, paper striped/mixed colours. Set quantity: 6. Pattern: Stripes.",
  "key_features": "Set quantity: 6\nPattern: Stripes",
  "specifications": "Material: paper\nSet quantity: 6\nPattern: Stripes"
 },
 "IN-XMAS-STRALA-LEAF": {
  "url": "https://www.ikea.com/in/en/p/strala-led-lighting-chain-battery-operated-leaf-gold-colour-20633266/",
  "name": "Gold leaf LED string lights, battery-operated",
  "description": "STRÅLA LED lighting chain, battery-operated leaf/gold-colour. Cord length between lights: 10 cm. Length to: 1st light 0.5 m.",
  "key_features": "Cord length between lights: 10 cm\nLength to: 1st light 0.5 m\nLuminous flux: 3 lm",
  "specifications": "Material: polycarbonate, plastic, polyester\nCord length between lights: 10 cm\nLength to: 1st light 0.5 m\nLuminous flux: 3 lm\nPower: 0.18 W\nTotal length: 4.5 m\nEstimated lifetime: 25000 hr"
 },
 "IN-XMAS-WREATH-60": {
  "url": "https://www.ikea.com/in/en/p/vinterfint-artificial-wreath-in-outdoor-green-20636590/",
  "name": "Green artificial Christmas wreath, 60 cm",
  "description": "VINTERFINT artificial wreath, in/outdoor green, 60 cm. Diameter: 60 cm.",
  "key_features": "Diameter: 60 cm",
  "specifications": "Material: polyethylene, plastic, steel, polypropylene, stainless steel\nDiameter: 60 cm"
 },
 "IN-XMAS-CUSHION-RED": {
  "url": "https://www.ikea.com/in/en/p/vinterfint-cushion-cover-christmas-tree-red-00636322/",
  "name": "Red Christmas tree cushion cover, 50 × 50 cm",
  "description": "VINTERFINT cushion cover, Christmas tree red, 50x50 cm. Length: 50 cm. Width: 50 cm.",
  "key_features": "Length: 50 cm\nWidth: 50 cm",
  "specifications": "Material: cotton\nLength: 50 cm\nWidth: 50 cm"
 },
 "IN-XMAS-GIFT-BAGS-3": {
  "url": "https://www.ikea.com/in/en/p/vinterfint-gift-bag-set-of-3-mixed-colours-mixed-patterns-40635858/",
  "name": "Christmas gift bags, set of 3",
  "description": "VINTERFINT gift bag, set of 3, mixed colours/mixed patterns. Quantity: 3 bags. Care: Machine wash at up to 40 °C.",
  "key_features": "Quantity: 3 bags\nCare: Machine wash at up to 40 °C",
  "specifications": "Material: cotton\nQuantity: 3 bags\nCare: Machine wash at up to 40 °C"
 },
 "IN-XMAS-GIFT-WRAP": {
  "url": "https://www.ikea.com/in/en/p/vinterfint-gift-wrap-roll-mixed-patterns-multicolour-50636107/",
  "name": "Christmas gift wrap rolls, mixed patterns",
  "description": "VINTERFINT gift wrap roll, mixed patterns/multicolour, 3x0.7 m/2.10 m². Length: 3 m. Width: 0.7 m.",
  "key_features": "Length: 3 m\nWidth: 0.7 m\nArea: 2.10 m²",
  "specifications": "Length: 3 m\nWidth: 0.7 m\nArea: 2.10 m²\nTotal length: 9 m\nPackage quantity: 3 pack"
 },
 "IN-TOFTBO-BATH-MAT": {
  "url": "https://www.ikea.com/in/en/p/toftbo-bath-mat-grey-white-melange-30610269/",
  "name": "Grey-white bath mat, 40 × 60 cm",
  "description": "TOFTBO bath mat, grey-white/mélange, 40x60 cm. Length: 60 cm. Width: 40 cm.",
  "key_features": "Length: 60 cm\nWidth: 40 cm\nArea: 0.24 m²",
  "specifications": "Material: polyester\nLength: 60 cm\nWidth: 40 cm\nArea: 0.24 m²"
 },
 "IN-BUMERANG-HANGERS-5": {
  "url": "https://www.ikea.com/in/en/p/bumerang-hanger-natural-80277834/",
  "name": "Natural wooden clothes hangers, pack of 5",
  "description": "BUMERANG hanger, natural, 5 pack. Width: 43 cm. Thickness: 12 mm.",
  "key_features": "Width: 43 cm\nThickness: 12 mm\nPackage quantity: 5 pack",
  "specifications": "Material: solid wood, steel\nWidth: 43 cm\nThickness: 12 mm\nPackage quantity: 5 pack"
 },
 "IN-LACK-SHELF": {
  "url": "https://www.ikea.com/in/en/p/lack-wall-shelf-white-70282181/",
  "name": "Wall shelf, 110 × 26 cm",
  "description": "LACK Wall shelf, white, 110x26 cm. Length: 110 cm. Depth: 26 cm.",
  "key_features": "Length: 110 cm\nDepth: 26 cm\nThickness: 5 cm",
  "specifications": "Material: particleboard, fibreboard, plastic, paper foil, paper, steel, polyester\nLength: 110 cm\nDepth: 26 cm\nThickness: 5 cm\nMax. load: 10 kg"
 },
 "IN-LACK-SIDE": {
  "url": "https://www.ikea.com/in/en/p/lack-side-table-black-brown-80352927/",
  "name": "Side table, 55 × 55 cm",
  "description": "LACK side table, black-brown, 55x55 cm. Length: 55 cm. Width: 55 cm.",
  "key_features": "Length: 55 cm\nWidth: 55 cm\nHeight: 45 cm",
  "specifications": "Material: particleboard, fibreboard, paper foil, paper, plastic\nLength: 55 cm\nWidth: 55 cm\nHeight: 45 cm\nMax. load: 10 kg"
 },
 "IN-TRONES-2": {
  "url": "https://www.ikea.com/in/en/p/trones-shoe-cabinet-storage-white-80397308/",
  "name": "Shoe storage cabinets, pack of 2",
  "description": "TRONES Shoe cabinet/storage, white, 52x39 cm. Width: 52 cm. Depth: 18 cm.",
  "key_features": "Width: 52 cm\nDepth: 18 cm\nHeight: 39 cm",
  "specifications": "Material: polypropylene, plastic\nWidth: 52 cm\nDepth: 18 cm\nHeight: 39 cm\nPackage quantity: 2 pack"
 },
 "IN-SAMLA-22L": {
  "url": "https://www.ikea.com/in/en/p/samla-box-with-lid-transparent-s39440828/",
  "name": "Clear storage box with lid, 22 L",
  "description": "SAMLA box with lid, transparent, 39x28x28 cm/22 l. Width: 39 cm. Depth: 28 cm.",
  "key_features": "Width: 39 cm\nDepth: 28 cm\nHeight: 28 cm",
  "specifications": "Material: polypropylene, plastic\nWidth: 39 cm\nDepth: 28 cm\nHeight: 28 cm\nVolume: 22 l"
 },
 "IN-SAMLA-5L": {
  "url": "https://www.ikea.com/in/en/p/samla-box-with-lid-transparent-s19440848/",
  "name": "Clear storage box with lid, 5 L",
  "description": "SAMLA box with lid, transparent, 28x20x14 cm/5 l. Width: 28 cm. Depth: 20 cm.",
  "key_features": "Width: 28 cm\nDepth: 20 cm\nHeight: 14 cm",
  "specifications": "Material: polypropylene, plastic\nWidth: 28 cm\nDepth: 20 cm\nHeight: 14 cm\nVolume: 5 l"
 },
 "IN-VAGSJON-BATH": {
  "url": "https://www.ikea.com/in/en/p/vagsjoen-bath-towel-orange-red-10610543/",
  "name": "Bath towel, 70 × 140 cm",
  "description": "VÅGSJÖN bath towel, orange-red, 70x140 cm. Length: 140 cm. Width: 70 cm.",
  "key_features": "Length: 140 cm\nWidth: 70 cm\nArea: 0.98 m²",
  "specifications": "Material: cotton\nLength: 140 cm\nWidth: 70 cm\nArea: 0.98 m²"
 },
 "IN-CROMA-MIXER": {
  "name": "Mixer grinder, 750 W, 3 jars",
  "url": "https://www.croma.com/croma-750-watt-3-jars-mixer-grinder-easy-cleaning-black-/p/308459",
  "description": "Croma mixer grinder with three detachable blades and overheat protection.",
  "specifications": "Power: 750 W\nSpeeds: 3\nLiquid jar: 1 L\nGrinding jar: 800 ml\nChutney jar: 300 ml\nMaterial: Plastic body and stainless steel blades",
  "key_features": "Power: 750 W\nSpeeds: 3\nLiquid jar: 1 L"
 },
 "IN-CROMA-KETTLE": {
  "name": "Electric kettle, 1500 W, 1.8 L",
  "url": "https://www.croma.com/croma-1500-watt-1-8-litre-electric-kettle-with-auto-shut-off-black-silver-/p/306529",
  "description": "Croma kettle with a detachable base and automatic shut-off.",
  "specifications": "Power: 1500 W\nCapacity: 1.8 L\nMaterial: Polypropylene and steel\nHeating plate: Aluminium",
  "key_features": "Power: 1500 W\nCapacity: 1.8 L\nMaterial: Polypropylene and steel"
 },
 "IN-GALA-TWIST": {
  "name": "Microfiber twist floor mop",
  "url": "https://www.bigbasket.com/pd/40118710/gala-microfibre-twist-mop-1-pc/",
  "description": "Gala Easy Twist floor mop with a microfibre head.",
  "specifications": "Pack quantity: 1 mop\nHead material: Microfibre",
  "key_features": "Pack quantity: 1 mop\nHead material: Microfibre"
 },
 "IN-SURF-MATIC-1": {
  "name": "Top-load laundry detergent powder, 1 kg",
  "url": "https://www.bigbasket.com/pd/266979/surf-excel-matic-top-load-detergent-powder-1-kg/",
  "description": "Surf Excel Matic powder for top-loading washing machines.",
  "specifications": "Net weight: 1 kg\nFormat: Powder",
  "key_features": "Net weight: 1 kg\nFormat: Powder"
 },
 "IN-DINERA-MUG": {
  "name": "Stoneware mug, 300 ml",
  "url": "https://www.ikea.com/in/en/p/dinera-mug-dark-grey-10362821/",
  "description": "A dark grey DINERA mug with a glazed stoneware body. It holds 300 ml and stands 9 cm tall.",
  "specifications": "Capacity: 300 ml\nHeight: 9 cm\nMaterial: Glazed stoneware\nCare: Microwave and dishwasher safe",
  "key_features": "Capacity: 300 ml\nHeight: 9 cm\nMaterial: Glazed stoneware"
 },
 "IN-OFTAST-BOWL": {
  "name": "White glass bowl, 15 cm",
  "url": "https://www.ikea.com/in/en/p/oftast-bowl-white-60258916/",
  "description": "The white OFTAST bowl is made of tempered opal glass.",
  "specifications": "Diameter: 15 cm\nHeight: 5 cm\nMaterial: Tempered opal glass",
  "key_features": "Diameter: 15 cm\nHeight: 5 cm\nMaterial: Tempered opal glass"
 },
 "IN-VAGSJON-HAND": {
  "name": "Hand towel, 40 × 70 cm",
  "url": "https://www.ikea.com/in/en/p/vagsjoen-hand-towel-orange-red-20610547/",
  "description": "Orange-red VÅGSJÖN cotton hand towel.",
  "specifications": "Length: 70 cm\nWidth: 40 cm\nMaterial: Cotton",
  "key_features": "Length: 70 cm\nWidth: 40 cm\nMaterial: Cotton"
 }
}
CONTENT = ("description", "key_features", "specifications")

def value(doc, key):
    return doc.get("fields", {}).get(key, {}).get("stringValue", "")

def write(doc, fields):
    patch = {k: {"stringValue": v} for k, v in fields.items() if value(doc, k) != v}
    condition = {"updateTime": doc["updateTime"]}
    if not patch:
        return {"verify": doc["name"], "currentDocument": condition}
    return {"update": {"name": doc["name"], "fields": patch},
            "updateMask": {"fieldPaths": list(patch)}, "currentDocument": condition}

def run():
    token = subprocess.check_output(["gcloud", "auth", "print-access-token"], text=True).strip()
    admin_fields = ["sku", "name", "retailer_url", "source_content_review", "published", "archived", *CONTENT]
    admin = records("products", admin_fields, token)
    listing = records("public_products", ["name", *CONTENT], token)
    updates = []
    expected = {}
    review = []
    for pid, public in listing.items():
        owner = admin.get(pid)
        if not owner:
            review.append((pid, "Missing admin record"))
            continue
        item = SOURCE.get(value(owner, "sku"))
        if (not item or value(owner, "retailer_url").strip().rstrip("/") != item["url"].rstrip("/")
                or value(owner, "name") != value(public, "name")
                or owner["fields"].get("archived", {}).get("booleanValue")
                or not owner["fields"].get("published", {}).get("booleanValue")):
            issue = "Verify original supplier, variant and specifications"
            review.append((value(owner,"name"), issue))
            update = write(owner, {"source_content_review": issue})
            if "update" in update:
                updates.append(update)
            continue
        fields = {k: item[k] for k in CONTENT}
        pair = [write(owner, {**fields, "source_content_review": ""}), write(public, fields)]
        if any("update" in w for w in pair):
            updates.extend(pair)
        expected[pid] = fields
    if len(updates) > 500:
        raise RuntimeError("Atomic update too large")
    if updates:
        request(":commit", {"writes":updates}, token)
    for collection in ("products", "public_products"):
        check = records(collection, list(CONTENT), token)
        for pid, fields in expected.items():
            if any(value(check[pid], k) != v for k, v in fields.items()):
                raise RuntimeError("Read-back failed: " + pid)
    print("SOURCE DETAILS VERIFIED:",len(expected),"of",len(listing),"public products")
    for name, issue in review:
        print("REVIEW:",name,"-",issue)
if __name__ == "__main__":
    run()
