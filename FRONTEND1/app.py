from flask import Flask, render_template, request,jsonify
import os
import numpy as np
import mysql.connector
from PIL import Image
import torch
import torch.nn as nn
import torch.nn.functional as F
from werkzeug.utils import secure_filename
import torchvision.transforms as T
from torchvision import models, transforms
from dotenv import load_dotenv
import google.generativeai as genai
import logging

# --- Configuration ---
ALLOWED_EXTENSIONS = {'npy', 'pt', 'png', 'jpg', 'jpeg'}
DEVICE = 'cpu'
UPLOAD_FOLDER = 'static/uploads'
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# --- Flask App ---
app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER



# Configure logging
logging.basicConfig(level=logging.DEBUG)
# Load environment variables
load_dotenv()
GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")
genai.configure(api_key=GOOGLE_API_KEY)
Geminimodel = genai.GenerativeModel("gemini-2.5-flash")

# --- MySQL Connection ---
mydb = mysql.connector.connect(
    host="localhost",
    user="root",
    password="",
    port="3306",
    database='protein'
)
mycursor = mydb.cursor()

# --- DB Helpers ---
def executionquery(query, values):
    mycursor.execute(query, values)
    mydb.commit()

def retrivequery1(query, values):
    mycursor.execute(query, values)
    return mycursor.fetchall()

def retrivequery2(query):
    mycursor.execute(query)
    return mycursor.fetchall()


# --- Routes ---
@app.route('/')
def index():
    return render_template('index.html')

@app.route('/register', methods=["GET", "POST"])
def register():
    if request.method == "POST":
        email = request.form['email']
        password = request.form['password']
        c_password = request.form['c_password']
        if password != c_password:
            return render_template('register.html', message="Confirm password does not match!")

        emails = [i[0] for i in retrivequery2("SELECT UPPER(email) FROM users")]
        if email.upper() in emails:
            return render_template('register.html', message="This email ID already exists!")

        executionquery("INSERT INTO users (email, password) VALUES (%s, %s)", (email, password))
        return render_template('login.html', message="Successfully Registered!")
    return render_template('register.html')



@app.route('/login', methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form['email']
        password = request.form['password']

        emails = [i[0] for i in retrivequery2("SELECT UPPER(email) FROM users")]
        if email.upper() not in emails:
            return render_template('login.html', message="This email ID does not exist!")

        db_password = retrivequery1("SELECT UPPER(password) FROM users WHERE email = %s", (email,))
        if password.upper() != db_password[0][0]:
            return render_template('login.html', message="Invalid Password!!")

        global user_email
        user_email = email
        return render_template('home.html')
    return render_template('login.html')

@app.route('/home')
def home():
    return render_template('home.html')

@app.route('/about')
def about():
    return render_template('about.html')



LABELS = [
    'Nucleoplasm', 'Nuclear membrane', 'Nucleoli', 'Nucleoli fibrillar center', 'Nuclear speckles',
    'Nuclear bodies', 'Endoplasmic reticulum', 'Golgi apparatus', 'Peroxisomes', 'Endosomes',
    'Lysosomes', 'Intermediate filaments', 'Actin filaments', 'Focal adhesion sites', 'Microtubules',
    'Microtubule ends', 'Cytokinetic bridge', 'Mitotic spindle', 'Microtubule organizing center',
    'Centrosome', 'Lipid droplets', 'Plasma membrane', 'Cell junctions', 'Mitochondria', 'Aggresome',
    'Cytosol', 'Cytoplasmic bodies', 'Rods & rings'
]



LABEL_INFO = {
    'Nucleoplasm': {
        'description': 'The semi-fluid substance within the nuclear membrane.',
        'function': 'Supports chromatin and nucleolus; involved in transcription and replication.',
        'location': 'Nucleus',
        'link': 'https://en.wikipedia.org/wiki/Nucleoplasm'
    },
    'Nuclear membrane': {
        'description': 'Double membrane enclosing the nucleus.',
        'function': 'Protects DNA and regulates material exchange between nucleus and cytoplasm.',
        'location': 'Nucleus',
        'link': 'https://en.wikipedia.org/wiki/Nuclear_membrane'
    },
    'Nucleoli': {
        'description': 'Dense spherical structures inside the nucleus.',
        'function': 'Synthesizes ribosomal RNA (rRNA) and assembles ribosomes.',
        'location': 'Nucleus',
        'link': 'https://en.wikipedia.org/wiki/Nucleolus'
    },
    'Nucleoli fibrillar center': {
        'description': 'Sub-region of the nucleolus containing DNA and transcription machinery.',
        'function': 'Site of early rRNA transcription.',
        'location': 'Nucleolus',
        'link': 'https://www.ncbi.nlm.nih.gov/pmc/articles/PMC3592974/'
    },
    'Nuclear speckles': {
        'description': 'Irregularly shaped nuclear domains rich in pre-mRNA splicing factors.',
        'function': 'Involved in RNA splicing and gene expression regulation.',
        'location': 'Nucleus',
        'link': 'https://en.wikipedia.org/wiki/Nuclear_speckles'
    },
    'Nuclear bodies': {
        'description': 'Small compartments in the nucleus.',
        'function': 'Participate in gene expression, RNA processing, and response to stress.',
        'location': 'Nucleus',
        'link': 'https://en.wikipedia.org/wiki/Nuclear_body'
    },
    'Endoplasmic reticulum': {
        'description': 'Network of membranous tubules and sacs.',
        'function': 'Protein and lipid synthesis, calcium storage, detoxification.',
        'location': 'Cytoplasm',
        'link': 'https://en.wikipedia.org/wiki/Endoplasmic_reticulum'
    },
    'Golgi apparatus': {
        'description': 'Organelle for protein modification and sorting.',
        'function': 'Modifies, sorts, and packages proteins for secretion.',
        'location': 'Near ER in cytoplasm',
        'link': 'https://en.wikipedia.org/wiki/Golgi_apparatus'
    },
    'Peroxisomes': {
        'description': 'Small organelles that contain oxidative enzymes.',
        'function': 'Break down fatty acids and detoxify harmful substances.',
        'location': 'Cytoplasm',
        'link': 'https://en.wikipedia.org/wiki/Peroxisome'
    },
    'Endosomes': {
        'description': 'Membrane-bound compartments inside cells.',
        'function': 'Sort internalized material and recycle membrane proteins.',
        'location': 'Cytoplasm',
        'link': 'https://en.wikipedia.org/wiki/Endosome'
    },
    'Lysosomes': {
        'description': 'Organelles containing digestive enzymes.',
        'function': 'Break down waste materials and cellular debris.',
        'location': 'Cytoplasm',
        'link': 'https://en.wikipedia.org/wiki/Lysosome'
    },
    'Intermediate filaments': {
        'description': 'Cytoskeletal components providing structural support.',
        'function': 'Maintain cell shape and resist tension.',
        'location': 'Cytoplasm',
        'link': 'https://en.wikipedia.org/wiki/Intermediate_filament'
    },
    'Actin filaments': {
        'description': 'Thin filaments part of the cytoskeleton.',
        'function': 'Support cell shape, enable movement, and muscle contraction.',
        'location': 'Cytoplasm and cell membrane',
        'link': 'https://en.wikipedia.org/wiki/Actin'
    },
    'Focal adhesion sites': {
        'description': 'Sites where cells adhere to the extracellular matrix.',
        'function': 'Signal transduction and mechanical linkage.',
        'location': 'Plasma membrane',
        'link': 'https://en.wikipedia.org/wiki/Focal_adhesion'
    },
    'Microtubules': {
        'description': 'Hollow rods composed of tubulin.',
        'function': 'Support cell shape, transport, and mitosis.',
        'location': 'Cytoplasm',
        'link': 'https://en.wikipedia.org/wiki/Microtubule'
    },
    'Microtubule ends': {
        'description': 'Dynamic growing or shrinking ends of microtubules.',
        'function': 'Critical for cell division and intracellular transport.',
        'location': 'Cytoplasm',
        'link': 'https://en.wikipedia.org/wiki/Microtubule'
    },
    'Cytokinetic bridge': {
        'description': 'Structure connecting daughter cells at end of mitosis.',
        'function': 'Final step in cell division (cytokinesis).',
        'location': 'Between dividing cells',
        'link': 'https://en.wikipedia.org/wiki/Cytokinesis'
    },
    'Mitotic spindle': {
        'description': 'Microtubule structure involved in chromosome segregation.',
        'function': 'Pulls chromosomes apart during mitosis.',
        'location': 'Cell center during mitosis',
        'link': 'https://en.wikipedia.org/wiki/Mitotic_spindle'
    },
    'Microtubule organizing center': {
        'description': 'Cell structure from which microtubules emerge.',
        'function': 'Regulates microtubule formation and orientation.',
        'location': 'Near nucleus (centrosome)',
        'link': 'https://en.wikipedia.org/wiki/Microtubule-organizing_center'
    },
    'Centrosome': {
        'description': 'Major microtubule organizing center in animal cells.',
        'function': 'Key role in organizing the mitotic spindle.',
        'location': 'Near nucleus',
        'link': 'https://en.wikipedia.org/wiki/Centrosome'
    },
    'Lipid droplets': {
        'description': 'Lipid storage organelles.',
        'function': 'Store neutral lipids and regulate lipid metabolism.',
        'location': 'Cytoplasm',
        'link': 'https://en.wikipedia.org/wiki/Lipid_droplet'
    },
    'Plasma membrane': {
        'description': 'Outer membrane of the cell.',
        'function': 'Controls entry and exit of substances; cell communication.',
        'location': 'Cell surface',
        'link': 'https://en.wikipedia.org/wiki/Cell_membrane'
    },
    'Cell junctions': {
        'description': 'Specialized structures joining cells.',
        'function': 'Enable communication and maintain tissue integrity.',
        'location': 'Cell membrane',
        'link': 'https://en.wikipedia.org/wiki/Cell_junction'
    },
    'Mitochondria': {
        'description': 'Energy-producing organelles.',
        'function': 'Generate ATP through cellular respiration.',
        'location': 'Cytoplasm',
        'link': 'https://en.wikipedia.org/wiki/Mitochondrion'
    },
    'Aggresome': {
        'description': 'Site for accumulation of misfolded proteins.',
        'function': 'Storage and potential degradation of faulty proteins.',
        'location': 'Near centrosome',
        'link': 'https://en.wikipedia.org/wiki/Aggresome'
    },
    'Cytosol': {
        'description': 'Fluid portion of the cytoplasm.',
        'function': 'Medium for metabolic reactions and molecular transport.',
        'location': 'Cytoplasm',
        'link': 'https://en.wikipedia.org/wiki/Cytosol'
    },
    'Cytoplasmic bodies': {
        'description': 'Membraneless organelles in the cytoplasm.',
        'function': 'Involved in RNA regulation and stress responses.',
        'location': 'Cytoplasm',
        'link': 'https://en.wikipedia.org/wiki/Cytoplasmic_granule'
    },
    'Rods & rings': {
        'description': 'Cytoplasmic structures involved in metabolism.',
        'function': 'Linked to nucleotide synthesis regulation.',
        'location': 'Cytoplasm',
        'link': 'https://en.wikipedia.org/wiki/Rods_and_rings'
    }
}




def get_label_details(predicted_labels):
    enriched = []
    for label in predicted_labels:
        info = LABEL_INFO.get(label, {})
        enriched.append({
            'label': label,
            'description': info.get('description', 'No description available.'),
            'function': info.get('function', 'Unknown'),
            'location': info.get('location', 'Unknown'),
            'link': info.get('link', '#')
        })
    return enriched



# CNN Model
class SimpleCNN(nn.Module):
    def __init__(self, num_classes=28):
        super(SimpleCNN, self).__init__()
        self.conv1 = nn.Conv2d(4, 32, kernel_size=3, padding=1)
        self.conv2 = nn.Conv2d(32, 64, kernel_size=3, padding=1)
        self.conv3 = nn.Conv2d(64, 128, kernel_size=3, padding=1)
        self.pool = nn.MaxPool2d(2, 2)
        self.dropout = nn.Dropout(0.3)
        self.fc1 = nn.Linear(128 * 64 * 64, 512)
        self.fc2 = nn.Linear(512, num_classes)

    def forward(self, x):
        x = self.pool(F.relu(self.conv1(x)))
        x = self.pool(F.relu(self.conv2(x)))
        x = self.pool(F.relu(self.conv3(x)))
        x = x.view(x.size(0), -1)
        x = self.dropout(F.relu(self.fc1(x)))
        return self.fc2(x)

# Load model
model = models.resnet34(pretrained=False)
model.fc = torch.nn.Linear(model.fc.in_features, len(LABELS))
model.load_state_dict(torch.load('Proteins Models/simplecnn_best.pth', map_location='cpu'))
model.eval()

# Define transform
transform = transforms.Compose([
    transforms.Resize((224, 224)),
    transforms.ToTensor()
])


# @app.route('/upload', methods=['GET', 'POST'])
# def upload():
#     prediction = None
#     uploaded_image = None
#     error = None

#     if request.method == 'POST':
#         if 'file' not in request.files or request.files['file'].filename == '':
#             error = 'No image uploaded'
#         else:
#             image_file = request.files['file']
#             uploaded_image = image_file.filename

#             # Save image to static/uploads
#             save_path = os.path.join('static/uploads', uploaded_image)
#             image_file.save(save_path)

#             # Transform and predict
#             image = Image.open(image_file).convert('RGB')
#             image = transform(image).unsqueeze(0)

#             with torch.no_grad():
#                 output = model(image)
#                 probs = torch.sigmoid(output).squeeze().numpy()

#             threshold = 0.5
#             predictions = [LABELS[i] for i, p in enumerate(probs) if p > threshold]
#             if not predictions:
#                 predictions = [LABELS[int(probs.argmax())]]

#             prediction = predictions

#     return render_template(
#         'upload.html',
#         prediction=prediction,
#         uploaded_image=uploaded_image,
#         error=error
#     )


@app.route('/upload', methods=['GET', 'POST'])
def upload():
    prediction = None
    prediction_details = None
    uploaded_image = None
    error = None

    if request.method == 'POST':
        if 'file' not in request.files or request.files['file'].filename == '':
            error = 'No image uploaded'
        else:
            image_file = request.files['file']
            uploaded_image = image_file.filename

            # Save image to static/uploads
            save_path = os.path.join('static/uploads', uploaded_image)
            image_file.save(save_path)

            # Transform and predict
            image = Image.open(image_file).convert('RGB')
            image = transform(image).unsqueeze(0)

            with torch.no_grad():
                output = model(image)
                probs = torch.sigmoid(output).squeeze().numpy()

            threshold = 0.5
            predictions = [LABELS[i] for i, p in enumerate(probs) if p > threshold]
            if not predictions:
                predictions = [LABELS[int(probs.argmax())]]

            prediction = predictions
            prediction_details = get_label_details(prediction)

    return render_template(
        'upload.html',
        prediction=prediction,
        prediction_details=prediction_details,
        uploaded_image=uploaded_image,
        error=error
    )



# Function to query Gemini model
def query_gemini_model(question, context=None):
    prompt = f"Context: {context}\nQuestion: {question}\nAnswer briefly:" if context else f"Question: {question}\nAnswer briefly:"
    response = Geminimodel.generate_content(prompt)
    return response.text.strip()


@app.route('/chat', methods=['POST'])
def chat():
    logging.debug(f"Received POST request to /chat")
    data = request.get_json()
    message = data.get('message')
    if not message:
        return jsonify({'response': 'No message provided.'}), 400

    response = query_gemini_model(message)
    if response:
        return jsonify({'response': response})
    else:
        return jsonify({'response': 'Error querying the model.'}), 500

# --- Run Server ---
if __name__ == "__main__":
    app.run(debug=True)
