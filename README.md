<div align="center">

# 🎓 TeachlyAI

[![Python](https://img.shields.io/badge/Python-3.8%2B-blue?logo=python&logoColor=white)](https://python.org)
[![React](https://img.shields.io/badge/React-18+-61DAFB?logo=react&logoColor=black)](https://reactjs.org)
[![Flask](https://img.shields.io/badge/Flask-2.0%2B-000000?logo=flask&logoColor=white)](https://flask.palletsprojects.com)
[![Ollama](https://img.shields.io/badge/Ollama-Cloud-000000?logo=ollama&logoColor=white)](https://ollama.com)
[![License](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

**Transform any topic into a comprehensive, structured course in seconds**

✨ AI-Powered • 🚀 Lightning Fast • 🎯 Production Ready

[Get Started](#-quick-start] • [View Demo](#-demo) • [Features](#-features) • [Documentation](#-documentation)

</div>

<p>
  <img src="./client//public/teachly.png" />
</p>

---

## 🌟 About

**TeachlyAI** harnesses the power of advanced AI models to automatically generate complete, well-structured educational courses on any topic. Whether you're teaching machine learning, history, or quantum physics, TeachlyAI creates comprehensive lesson plans with modules, objectives, and content—all in a matter of seconds.

### 🎯 Why TeachlyAI?

- ⚡ **Instant Course Generation**: Go from idea to complete course in seconds
- 🧠 **Smart AI**: Powered by Ollama's state-of-the-art `gpt-oss:120b-cloud` model
- � **Structured Output**: Automatically organizes content into modules, lessons, and learning objectives
- 💾 **Save & Replay**: Store generated courses and access them anytime
- 🎨 **Beautiful Interface**: Modern, responsive UI built with React and Vite
- 🔒 **Type-Safe**: Built with Pydantic for robust data validation

---

## ✨ Features

### 🤖 Intelligent Course Generation
- Enter any topic and get a complete course structure
- Customize audience level (beginner, intermediate, advanced)
- Adjust course duration and size
- Support for multiple AI models

### 📚 Rich Course Structure
- **Modules**: Organized learning units
- **Lessons**: Detailed lesson plans with objectives
- **Content**: Comprehensive explanations and examples
- **Exercises**: Practice problems and assessments

### 🎨 Modern Tech Stack
- **Backend**: Flask API with Python
- **Frontend**: React + TypeScript + Vite
- **AI**: Ollama with gpt-oss model
- **Database**: SQLite for course persistence
- **Validation**: Pydantic schemas

### 🔧 Developer Experience
- Clean, well-documented code
- Type-safe with TypeScript and Pydantic
- Easy setup with `uv` and `npm`
- Hot-reload development
- Comprehensive error handling

---

## 🚀 Quick Start

### Prerequisites

Ensure you have the following installed:
- **Python** 3.8 or higher
- **Node.js** 16 or higher  
- **Ollama** (for AI model access)

### Installation

<details>
<summary><b>📦 Backend Setup</b></summary>

```bash
# Navigate to the backend directory
cd server

# Install dependencies (uv recommended for speed)
uv sync
# Alternative: pip install -r requirements.txt

# Configure Ollama cloud model
ollama signin
ollama pull gpt-oss:120b-cloud

# Start the Flask server
uv run main.py
```

The backend will be available at `http://127.0.0.1:5001`

</details>

<details>
<summary><b>🎨 Frontend Setup</b></summary>

```bash
# Navigate to the frontend directory
cd client

# Install dependencies
npm install

# Start the development server
npm run dev
```

The frontend will be available at `http://localhost:5173`

</details>

### 🎯 That's It!

Open your browser to `http://localhost:5173` and start generating courses!

---

## 📖 Usage

1. **Launch the Application**
   ```bash
   # Terminal 1 - Backend
   cd server && uv run main.py
   
   # Terminal 2 - Frontend
   cd client && npm run dev
   ```

2. **Generate a Course**
   - Enter your topic (e.g., "Introduction to Neural Networks")
   - Select audience level
   - Choose course duration
   - Click **Generate Course**

3. **Explore Your Course**
   - Browse through generated modules
   - Review lesson content
   - Save for future reference

---

## 🏗️ Architecture

```
┌─────────────────┐         ┌─────────────────┐         ┌─────────────────┐
│   React App     │────────▶│   Flask API     │────────▶│   Ollama AI     │
│   (Frontend)    │         │   (Backend)     │         │   (gpt-oss)     │
└─────────────────┘         └─────────────────┘         └─────────────────┘
                                    │
                                    ▼
                           ┌─────────────────┐
                           │  SQLite DB      │
                           │  (Courses)      │
                           └─────────────────┘
```

### 🔄 Generation Pipeline

1. **User Input** → React captures topic and preferences
2. **API Request** → Flask receives generation request
3. **AI Processing** → Ollama generates structured course content
4. **Response Cleaning** → Remove AI artifacts and normalize JSON
5. **Validation** → Pydantic ensures data integrity
6. **Storage** → Save course to SQLite database
7. **Display** → React renders the beautiful course interface

---

## 📚 API Documentation

### Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/course/generate` | Generate a new course |
| `GET` | `/course/<id>` | Retrieve a saved course |
| `GET` | `/courses` | List all saved courses |
| `GET` | `/health` | Health check |

### Example Request

```bash
curl -X POST http://localhost:5001/course/generate \
  -H "Content-Type: application/json" \
  -d '{
    "topic": "Machine Learning Fundamentals",
    "audience_level": "beginner",
    "size": "medium",
    "weeks": 4
  }'
```

---

## 🛠️ Tech Stack

### Backend
- **Flask** - Web framework
- **Pydantic** - Data validation
- **SQLite** - Database
- **Ollama** - AI model integration
- **uv** - Fast Python package manager

### Frontend
- **React 18** - UI framework
- **TypeScript** - Type safety
- **Vite** - Build tool
- **Tailwind CSS** - Styling (optional)

---

## 🔧 Configuration

### Environment Variables

```bash
# Optional: Ollama Cloud API Key (if using direct API calls)
OLLAMA_API_KEY=your_api_key_here
```

### Model Selection

Default model: `gpt-oss:120b-cloud`

You can specify alternative models in the API request:
```json
{
  "topic": "Your Topic",
  "model": "custom-model-name"
}
```

---

## � Troubleshooting

| Issue | Solution |
|-------|----------|
| **Model not found** | Run `ollama pull gpt-oss:120b-cloud` |
| **Auth errors** | Run `ollama signin` |
| **CORS issues** | Ensure backend runs on port 5001 |
| **JSON parsing errors** | Check server logs for AI response artifacts |

---

## 📂 Project Structure

```
teachly/
├── 📁 client/                 # React frontend
│   ├── 📁 src/
│   │   ├── api.ts            # API client
│   │   ├── App.tsx           # Main component
│   │   └── ...
│   ├── package.json
│   └── vite.config.ts
│
├── 📁 server/                # Flask backend
│   ├── generator.py          # Course generation logic
│   ├── main.py              # Flask app entry point
│   ├── database.py          # Database operations
│   ├── schema.py            # Pydantic models
│   ├── requirements.txt     # Python dependencies
│   └── pyproject.toml
│
└── README.md
```

---

## 🤝 Contributing

Contributions are welcome! Here's how you can help:

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

---

## 📝 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

---

## � Acknowledgments

- **Ollama** for providing the amazing AI models
- **OpenAI** for the Harmony response format
- The open-source community for the incredible tools and libraries

---

<div align="center">

## ⭐ Star us on GitHub!

If you find TeachlyAI useful, please consider giving it a star ⭐

**Built with ❤️ by [TechWithStevie](https://github.com/techwithstevie)**

[🔝 Back to Top](#-teachlyai)

</div>