from flask import Flask, render_template_string, request
import pandas as pd
import os

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = r"C:\Users\pranj\OneDrive\Desktop\predict restruant profitability\uploads"
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# Default file paths
DEFAULT_INGREDIENTS_FILE = r"C:\Users\pranj\OneDrive\Desktop\predict restruant profitability\ingredients_cost.csv"
DEFAULT_RECIPE_FILE = r"C:\Users\pranj\OneDrive\Desktop\predict restruant profitability\recipe_breakdown.csv"
DEFAULT_SALES_FILE = r"C:\Users\pranj\OneDrive\Desktop\predict restruant profitability\menu_sales_with_ingredients.csv"

# HTML Template
TEMPLATE = '''
<!DOCTYPE html>
<html>
<head>
<title>Menu Profit & Pricing Dashboard</title>
<style>
@import url('https://fonts.googleapis.com/css2?family=Poppins:wght@400;600&display=swap');
body {
    font-family: 'Poppins', sans-serif;
    background: linear-gradient(to right, #e0eafc, #cfdef3);
    display: flex;
    justify-content: center;
    padding-top:50px;
}
.container {
    background: rgba(255,255,255,0.15);
    backdrop-filter: blur(10px);
    border-radius: 20px;
    padding: 30px;
    width: 750px;
    text-align: center;
    box-shadow: 0 8px 32px 0 rgba(31,38,135,0.37);
}
h1 { margin-bottom: 20px; color: #333;}
select, input, button { padding: 10px; margin:10px 0; width: 80%; border-radius: 8px; border: none; }
button { background: #6c63ff; color:white; font-weight:600; cursor:pointer;}
table { width: 100%; border-collapse: collapse; margin-top:20px;}
th, td { border:1px solid #ddd; padding:8px; text-align:center;}
th { background-color:#6c63ff; color:white;}
</style>
</head>
<body>
<div class="container">
<h1>Menu Profit & Pricing Dashboard</h1>

<form method="POST" enctype="multipart/form-data">
    <h3>1. Upload Ingredients CSV</h3>
    <input type="file" name="ingredients_file" accept=".csv"><br>

    <h3>2. Upload Recipe CSV</h3>
    <input type="file" name="recipe_file" accept=".csv"><br>

    <h3>3. Upload Sales/Menu CSV (optional)</h3>
    <input type="file" name="sales_file" accept=".csv"><br><br>

    <h3>Select Item</h3>
    <select name="item" required>
        <option value="">Select Item</option>
        {% for item in items %}
        <option value="{{item}}" {% if selected_item==item %}selected{% endif %}>{{item}}</option>
        {% endfor %}
    </select><br>

    <button type="submit" name="load_item">Load Item Ingredients</button>

    {% if selected_item %}
        <h3>Enter Ingredient Quantities</h3>
        {% for ing in ingredients_list %}
            <label>{{ing['Ingredient']}} (default qty: {{ing['QuantityUsed']}}{{ing['Unit']}})</label><br>
            <input type="number" step="0.01" name="ing_{{loop.index0}}" value="{{ing['QuantityUsed']}}" required><br>
            <input type="hidden" name="ing_name_{{loop.index0}}" value="{{ing['Ingredient']}}">
            <input type="hidden" name="ing_unit_{{loop.index0}}" value="{{ing['Unit']}}">
        {% endfor %}
        <input type="hidden" name="total_ingredients" value="{{ingredients_list|length}}">

        <h3>Enter Selling Price</h3>
        <input type="number" step="0.01" name="selling_price" placeholder="Enter Selling Price" value="{{selling_price}}" required><br>

        <button type="submit" name="calculate_profit">Calculate Profit</button>
    {% endif %}
</form>

{% if profit is not none %}
<h3>Total Ingredient Cost: ₹{{cost}}</h3>
<h3>Profit: ₹{{profit}}</h3>
<h3>Profit Margin: {{margin}}%</h3>
<h3>Pricing Feedback: {{price_feedback}}</h3>
{% endif %}

{% if items_summary %}
<h3>Items Sorted by Profit Margin (High → Low)</h3>
<table>
    <tr>
        <th>Item</th>
        <th>Profit (₹)</th>
        <th>Margin (%)</th>
        <th>Price Feedback</th>
    </tr>
    {% for it in items_summary %}
    <tr>
        <td>{{it['Item']}}</td>
        <td>{{it['Profit']}}</td>
        <td>{{it['Margin']}}</td>
        <td>{{it['PriceFeedback']}}</td>
    </tr>
    {% endfor %}
</table>
{% endif %}

</div>
</body>
</html>
'''

# Helper to load datasets
def load_data(ing_file=None, recipe_file=None, sales_file=None):
    try:
        ingredients = pd.read_csv(ing_file) if ing_file else pd.read_csv(DEFAULT_INGREDIENTS_FILE)
        recipe = pd.read_csv(recipe_file) if recipe_file else pd.read_csv(DEFAULT_RECIPE_FILE)
        sales = pd.read_csv(sales_file) if sales_file else pd.read_csv(DEFAULT_SALES_FILE)
        return ingredients, recipe, sales
    except:
        return None, None, None

@app.route('/', methods=['GET','POST'])
def index():
    selected_item = ''
    selling_price = ''
    cost = None
    profit = None
    margin = None
    price_feedback = ''
    ingredients_list = []
    items_summary = []

    # Handle uploads
    ing_file = recipe_file = sales_file = None
    if request.method=='POST':
        if 'ingredients_file' in request.files and request.files['ingredients_file'].filename != '':
            f = request.files['ingredients_file']
            path = os.path.join(app.config['UPLOAD_FOLDER'], f.filename)
            f.save(path)
            ing_file = path
        if 'recipe_file' in request.files and request.files['recipe_file'].filename != '':
            f = request.files['recipe_file']
            path = os.path.join(app.config['UPLOAD_FOLDER'], f.filename)
            f.save(path)
            recipe_file = path
        if 'sales_file' in request.files and request.files['sales_file'].filename != '':
            f = request.files['sales_file']
            path = os.path.join(app.config['UPLOAD_FOLDER'], f.filename)
            f.save(path)
            sales_file = path

    ingredients_df, recipe_df, sales_df = load_data(ing_file, recipe_file, sales_file)
    if ingredients_df is None or recipe_df is None:
        return "Error loading datasets."

    items = recipe_df['ItemName'].unique()

    # BUTTON LOGIC
    if request.method=='POST':
        if 'load_item' in request.form:
            selected_item = request.form.get('item','')
            if selected_item:
                ingredients_list = recipe_df[recipe_df['ItemName']==selected_item].to_dict('records')

        elif 'calculate_profit' in request.form:
            selected_item = request.form.get('item','')
            if selected_item:
                ingredients_list = recipe_df[recipe_df['ItemName']==selected_item].to_dict('records')
                selling_price = float(request.form.get('selling_price',0))
                total_ingredients = int(request.form.get('total_ingredients',0))
                total_cost = 0
                for i in range(total_ingredients):
                    ing_name = request.form[f'ing_name_{i}']
                    ing_unit = request.form[f'ing_unit_{i}']
                    qty_used = float(request.form[f'ing_{i}'])
                    ing_row = ingredients_df[ingredients_df['Ingredient']==ing_name].iloc[0]
                    cost_per_unit = ing_row['CostPerUnit']
                    cost_unit = ing_row['Unit']

                    # Normalize quantities
                    qty_norm = qty_used
                    if ing_unit=='g' and cost_unit=='kg': qty_norm /=1000
                    if ing_unit=='ml' and cost_unit=='L': qty_norm /=1000
                    if cost_unit=='100g': qty_norm /=100

                    total_cost += qty_norm*cost_per_unit

                profit = round(selling_price - total_cost,2)
                margin = round((profit/selling_price)*100,2)
                cost = round(total_cost,2)

                # Pricing feedback (High/Moderate/Low demand)
                if margin > 50:
                    price_feedback = "High demand"
                elif margin >= 25:
                    price_feedback = "Moderate demand"
                else:
                    price_feedback = "Low demand"

                # Summary table
                items_summary.append({
                    'Item': selected_item,
                    'Profit': profit,
                    'Margin': margin,
                    'PriceFeedback': price_feedback
                })
                items_summary = sorted(items_summary, key=lambda x: x['Margin'], reverse=True)

    return render_template_string(TEMPLATE, items=items, selected_item=selected_item,
                                  selling_price=selling_price, ingredients_list=ingredients_list,
                                  cost=cost, profit=profit, margin=margin,
                                  price_feedback=price_feedback, items_summary=items_summary)

if __name__=="__main__":
    app.run(debug=True)
