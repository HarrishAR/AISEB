from flask import Flask, render_template, Response, request, jsonify
from flask_cors import CORS
from backend.db_helper import *
import main  # CRITICAL FIX: Import the module itself, not '*'
import os
import sys

app = Flask(__name__)
CORS(app)

"""
Code for the database backend server. 
"""

# Receiving the sign_up data credentials 
@app.route('/signup_data', methods=['POST'])
def signup_data():
    data = request.get_json()
    if((insert_signup(data['signupEmail'], data['username'], data['signupPassword'])) == 1):
        response_data = {'message': 'Data inserted successfully!'}
    else:
        response_data = {'message': 'Error in inserting the Data!'}
    return jsonify(response_data)


# Receiving the login_data credentials
@app.route('/login_data', methods=['POST'])
def login_data():
    data = request.get_json()
    print(data)
    response_data = search_login_credentials(data['email'], data['password'])
    if response_data:
        return jsonify(response_data)   
    return jsonify({'message': 'Data not found!'})


# Router to render the index HTML template
@app.route('/')
def index_page():
    return render_template('index.html')


# Router to render the Main Quiz HTML template
@app.route('/quiz_html')
def quix_page():
    # --- CRITICAL FIX: Reset the AI session counters when the quiz page is loaded ---
    main.reset_session()
    return render_template('quiz.html')


# --- ROUTE TO GET MALPRACTICE STATUS ---
@app.route('/get_status')
def get_status():
    """
    Returns the live warning count and last status to the frontend.
    """
    # CRITICAL FIX: Access the variables directly through the 'main' namespace
    return jsonify({
        'count': main.malpractice_counter,
        'status': main.last_ai_status,
        'terminate': main.malpractice_counter >= 5
    })


# --- NEW ROUTE: DETECT TAB SWITCHING ---
@app.route('/tab_switch', methods=['POST'])
def tab_switch():
    """Receives a ping from JS if the user switches tabs or minimizes the window."""
    main.malpractice_counter += 1
    main.last_ai_status = f"WARNING {main.malpractice_counter}/5: Tab Switching / Screen Left!"
    
    # Log it to the file instantly
    with open('activity.txt', 'a') as file:
        file.write(f"Tab Switching Detected | Warnings: {main.malpractice_counter}\n")
        
    return jsonify({'status': 'strike_added'})


# Router to stream video frames
@app.route('/video_feed')
def video_feed():
    # CRITICAL FIX: Call the generator through the 'main' namespace
    return Response(main.proctoringAlgo(), mimetype='multipart/x-mixed-replace; boundary=frame')


# Router to stop the camera and flask server
@app.route('/stop_camera')
def stop_camera():
    # CRITICAL FIX: Modify the running state and call main_app through the namespace
    main.running = False
    main.main_app()
    print('Camera and Server stopping.....')
    
    # Soft exit to ensure file writing completes before process death
    os._exit(0) 
    return 


# main function
if __name__ == "__main__":
    print("Starting the Python Flask Server.....")
    # CRITICAL FIX: use_reloader=False prevents the webcam from getting locked by duplicate processes
    app.run(port=5000, debug=True, threaded=True, use_reloader=False)