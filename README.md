# LinkedIn Post Generator

A local web application that generates engaging LinkedIn posts from URLs and local files using Claude AI.

## Features

- **URL Content Extraction**: Fetch and parse content from web articles, blogs, and documentation
- **Local File Processing**: Support for PDFs, DOCX, images, ZIP files, and plain text
- **Multiple Tones**: Choose from 7 predefined tones or create your own custom tone
- **AI-Powered Generation**: Uses Claude claude-sonnet-4-20250514 to create LinkedIn-optimized posts
- **One-Click Copy**: Easily copy generated posts to clipboard
- **Character Counter**: Visual indicator for LinkedIn's 3000 character limit

## Quick Start

1. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

2. **Configure your API key**:
   ```bash
   cp .env.example .env
   # Edit .env and add your Anthropic API key
   ```

3. **Run the application**:
   ```bash
   uvicorn app.main:app --reload
   ```

4. **Open your browser** to `http://localhost:8000`

## Configuration

Create a `.env` file with the following variables:

```
ANTHROPIC_API_KEY=your-api-key-here
CONTENT_FOLDER=./content
```

- `ANTHROPIC_API_KEY` (required): Your Anthropic API key
- `CONTENT_FOLDER` (optional): Path to folder containing local files to process (defaults to `./content`)

## Supported File Types

- **PDF**: Extracts text content
- **DOCX/DOC**: Extracts text from Word documents
- **Images** (PNG, JPG, JPEG, GIF, WEBP, BMP): Analyzed using Claude's vision capabilities
- **ZIP**: Extracts and processes contained files
- **Text files** (TXT, MD, CSV, JSON): Reads plain text content

## Available Tones

1. **Professional**: Polished business networking style
2. **Casual**: Friendly and conversational
3. **Thought Leadership**: Expert positioning with unique insights
4. **Storytelling**: Engaging narrative format
5. **Educational**: Informative teaching style
6. **Inspirational**: Motivational and uplifting
7. **Humorous**: Light-hearted while professional
8. **Custom**: Define your own tone

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/` | Serve main UI |
| GET | `/api/tones` | Get available tones |
| GET | `/api/files` | List files in content folder |
| POST | `/api/files/parse` | Parse selected files |
| POST | `/api/generate` | Generate post from URLs/files |

## Project Structure

```
linkedin-post-generator/
├── app/
│   ├── __init__.py
│   ├── main.py              # FastAPI app entry point
│   ├── routes.py            # API endpoints
│   ├── services/
│   │   ├── __init__.py
│   │   ├── url_extractor.py # Extract content from URLs
│   │   ├── file_parser.py   # Parse PDFs, DOCX, images, zips
│   │   └── post_generator.py # Claude API integration
│   └── static/
│       ├── index.html       # Main UI
│       ├── styles.css       # Styling
│       └── app.js           # Frontend logic
├── content/                  # Default local content folder
├── requirements.txt
├── .env.example
└── README.md
```

## License

MIT
