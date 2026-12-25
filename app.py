from flask import Flask, render_template, request, redirect

app = Flask(__name__)

# Temporary list to store donation records
donations_list = [
    {"name": "Rahul Sharma", "amount": "500", "message": "For blanket distribution"},
    {"name": "Priya Verma", "amount": "200", "message": "For food packets"}
]

# Temporary list to store help location requests
help_requests = []

@app.route('/')
def home():
    total_amount = sum(int(item['amount']) for item in donations_list)
    return render_template('index.html', donations=donations_list, total=total_amount, requests=help_requests)

@app.route('/donate', methods=['POST'])
def donate():
    name = request.form.get('name')
    amount = request.form.get('amount')
    message = request.form.get('message')
    
    if name and amount:
        donations_list.append({"name": name, "amount": amount, "message": message})
    return redirect('/')

@app.route('/report_need', methods=['POST'])
def report_need():
    location = request.form.get('location')
    need_type = request.form.get('need_type')
    
    if location and need_type:
        help_requests.append({"location": location, "need_type": need_type})
    return redirect('/')

if __name__ == '__main__':
    app.run(debug=True)