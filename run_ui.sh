#!/bin/bash
echo "Starting IT Support Assistant UI..."
echo ""
echo "The app will open in your browser at http://localhost:8501"
echo "Press Ctrl+C to stop the server"
echo ""
python -m streamlit run streamlit_app.py --server.port 8501
