"""Synthetic marketplace catalogue and supplier discovery."""
import math, json
from src.database import connect, init_db

SELLERS=[
("Sri Lakshmi Packaging Industries","Manufacturer","Hyderabad",17.3850,78.4867,4.5),
("GreenPack Wholesale Suppliers","Wholesaler","Secunderabad",17.4399,78.4983,4.3),
("Metro Cartons & Distributors","Distributor","Kukatpally",17.4948,78.3996,4.1),
("UrbanNest Furniture Studio","Furniture store","Madhapur",17.4483,78.3915,4.6),
("HomeStyle Furnishings","Retail shop","Kondapur",17.4698,78.3660,4.2),
("CityMart Retail & Home Supplies","Retail shop","Ameerpet",17.4375,78.4483,4.0)]
PRODUCTS=[
("Packaging","5-ply Corrugated Shipping Carton","300x200x150 mm; 5-ply",19,100,8000,7,0),
("Packaging","3-ply Corrugated Carton","300x200x150 mm; 3-ply",15,100,10000,5,0),
("Packaging","Printed E-commerce Box","5-ply; custom print",24,500,5000,9,1200),
("Packaging","Kraft Paper Mailer","Recyclable kraft",8,500,20000,4,500),
("Packaging","Bubble Wrap Roll","1 m x 50 m",420,5,250,3,80),
("Packaging","Packaging Tape Carton","48 mm clear tape",650,2,300,2,60),
("Furniture","Dressing Table with Mirror","Engineered wood; mirror included",8500,1,12,5,450),
("Furniture","Wooden Study Table","Compact engineered wood",6200,1,18,4,350),
("Furniture","Two-Door Wardrobe","Engineered wood; 2 door",11500,1,8,8,800),
("Furniture","Queen Bed Frame","Engineered wood",14500,1,6,10,1000),
("Furniture","Office Ergonomic Chair","Adjustable height",4800,1,25,3,250),
("Furniture","Bookshelf 5 Tier","Engineered wood",3200,1,20,4,200),
("Home","LED Desk Lamp","Rechargeable LED",950,1,60,2,60),
("Home","Storage Organizer Set","Plastic; 6 pieces",750,1,100,2,50),
("Home","Curtain Pair","Window size; polyester",1250,1,40,3,80),
("Home","Bedsheet Double","Cotton blend",899,1,75,2,50),
("Electronics","Wireless Keyboard Mouse Combo","2.4 GHz wireless",1450,1,45,2,80),
("Electronics","Bluetooth Speaker","Portable; 10W",2200,1,30,3,100),
("Electronics","USB-C Hub","6-in-1 adapter",1850,1,35,2,70),
("Electronics","Monitor 24 inch","Full HD IPS",8900,1,10,5,350),
("Furniture","Dining Chair","Solid wood finish",2800,1,30,4,250),
("Home","Wall Mirror","Rectangular; 24x36 inch",1650,1,22,3,120),
("Packaging","Corrugated Sheet","5-ply; 600x400 mm",32,200,6000,6,0),
("Packaging","Paper Carry Bag","Kraft paper; medium",6,500,15000,5,300),
("Home","Shoe Rack","3-tier engineered wood",2450,1,16,5,250),
("Electronics","Surge Protector","6 socket; overload protection",1150,1,50,2,90)]
def haversine_km(lat1,lon1,lat2,lon2):
    if None in (lat1,lon1,lat2,lon2): return None
    r=6371; p1,p2=math.radians(lat1),math.radians(lat2)
    dp=math.radians(lat2-lat1); dl=math.radians(lon2-lon1)
    a=math.sin(dp/2)**2+math.cos(p1)*math.cos(p2)*math.sin(dl/2)**2
    return 2*r*math.asin(math.sqrt(a))
def seed_demo():
    init_db()
    with connect() as c:
        if c.execute("SELECT COUNT(*) FROM sellers").fetchone()[0]: return
        for cat in sorted({p[0] for p in PRODUCTS}): c.execute("INSERT OR IGNORE INTO categories(name) VALUES(?)",(cat,))
        for s in SELLERS:
            cur=c.execute("INSERT INTO sellers(name,seller_type,address,latitude,longitude,rating,is_demo) VALUES(?,?,?,?,?,?,1)",s)
            sid=cur.lastrowid
            for i,p in enumerate(PRODUCTS):
                if (i+sid)%3==0 or (sid<=3 and p[0]=="Packaging") or (sid>=4 and p[0] in ("Furniture","Home","Electronics")):
                    cid=c.execute("SELECT id FROM categories WHERE name=?",(p[0],)).fetchone()[0]
                    variation=1+(sid-3)*0.025
                    c.execute("""INSERT INTO products(seller_id,category_id,name,description,specifications,unit_price,moq,stock,delivery_days,delivery_charge,is_demo)
                    VALUES(?,?,?,?,?,?,?,?,?,?,1)""",(sid,cid,p[1],p[1],p[2],round(p[3]*variation,2),p[4],p[5],p[6],p[7]))
def catalogue(category=None, search=""):
    seed_demo()
    sql="""SELECT p.*,s.name seller_name,s.seller_type,s.address,s.latitude,s.longitude,s.rating,c.name category
    FROM products p JOIN sellers s ON s.id=p.seller_id LEFT JOIN categories c ON c.id=p.category_id WHERE 1=1"""
    args=[]
    if category and category!="All": sql+=" AND c.name=?"; args.append(category)
    if search: sql+=" AND (p.name LIKE ? OR p.description LIKE ? OR s.name LIKE ?)"; args += [f"%{search}%"]*3
    with connect() as c: return [dict(r) for r in c.execute(sql+" ORDER BY p.name",args).fetchall()]

if __name__ == "__main__":
    seed_demo()
    print(f"Seeded {len(SELLERS)} synthetic sellers and {len(PRODUCTS)} product templates.")
