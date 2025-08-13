
# reddit_ideator.py
# Compact Reddit scraping → summarization → product ideas → copy → HTML mockups pipeline
# Now with improved homepage & dashboard UI (classic colors + animations)

import os
import json
import argparse
import praw
import openai
from datetime import datetime, timedelta
from jinja2 import Template

# Load environment variables
from dotenv import load_dotenv
load_dotenv()

openai.api_key = os.getenv("OPENAI_API_KEY")
REDDIT_CLIENT_ID = os.getenv("REDDIT_CLIENT_ID")
REDDIT_CLIENT_SECRET = os.getenv("REDDIT_CLIENT_SECRET")
REDDIT_USER_AGENT = "RedditIdeator/0.1"

# Jinja2 HTML templates with animations & classic colors
landing_template = Template("""
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{{ idea['title'] }}</title>
<style>
  body { font-family: Arial, sans-serif; background-color: #1A1A2E; color: #F8F1E9; margin: 0; padding: 0; }
  header { text-align: center; padding: 50px 20px; background-color: #16213E; animation: fadeIn 2s ease-in; }
  h1 { font-size: 3rem; color: #E9C46A; margin-bottom: 10px; }
  p.tagline { font-size: 1.2rem; color: #A8DADC; }
  section { padding: 20px; max-width: 800px; margin: auto; }
  .feature-card { background: #0F3460; border-radius: 12px; padding: 20px; margin: 15px 0; transition: transform 0.3s ease, box-shadow 0.3s ease; }
  .feature-card:hover { transform: scale(1.03); box-shadow: 0px 4px 20px rgba(0,0,0,0.4); }
  footer { text-align: center; padding: 20px; font-size: 0.8rem; color: #B8B8B8; }
  @keyframes fadeIn { from { opacity: 0; transform: translateY(-20px); } to { opacity: 1; transform: translateY(0); } }
</style>
</head>
<body>
  <header>
    <h1>{{ idea['title'] }}</h1>
    <p class="tagline">{{ idea['tagline'] }}</p>
  </header>
  <section>
    <h2>Key Features</h2>
    {% for f in idea['features'] %}
      <div class="feature-card">{{ f }}</div>
    {% endfor %}
  </section>
  <footer>Generated {{ date }}</footer>
</body>
</html>
""")

def fetch_reddit_posts(subreddits, limit, weeks_back):
    reddit = praw.Reddit(
        client_id=REDDIT_CLIENT_ID,
        client_secret=REDDIT_CLIENT_SECRET,
        user_agent=REDDIT_USER_AGENT
    )
    posts_data = []
    after_date = datetime.utcnow() - timedelta(weeks=weeks_back)
    for sub in subreddits.split("+"):
        for post in reddit.subreddit(sub).top(time_filter="week", limit=limit):
            if datetime.utcfromtimestamp(post.created_utc) >= after_date:
                posts_data.append({
                    "title": post.title,
                    "selftext": post.selftext,
                    "score": post.score,
                    "url": post.url
                })
    return posts_data

def summarize_posts(posts):
    content = "\n".join([p["title"] + ": " + p["selftext"] for p in posts if p["selftext"]])
    prompt = f"Summarize the main pain points, desires, and needs from these Reddit posts:\n{content}"
    resp = openai.ChatCompletion.create(
        model="gpt-4o-mini",
        messages=[{"role": "user", "content": prompt}]
    )
    return resp.choices[0].message["content"]

def generate_ideas(summary):
    prompt = f"Based on this summary, propose 3 innovative digital product ideas with title, tagline, and 3 features each:\n{summary}"
    resp = openai.ChatCompletion.create(
        model="gpt-4o-mini",
        messages=[{"role": "user", "content": prompt}]
    )
    return json.loads(resp.choices[0].message["content"])

def render_landing_pages(ideas, output_dir):
    os.makedirs(output_dir, exist_ok=True)
    for idx, idea in enumerate(ideas, start=1):
        html = landing_template.render(idea=idea, date=datetime.utcnow().strftime("%Y-%m-%d"))
        with open(os.path.join(output_dir, f"landing_{idx}.html"), "w", encoding="utf-8") as f:
            f.write(html)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--subreddits", required=True)
    parser.add_argument("--limit", type=int, default=50)
    parser.add_argument("--weeks_back", type=int, default=1)
    args = parser.parse_args()

    posts = fetch_reddit_posts(args.subreddits, args.limit, args.weeks_back)
    print(f"Fetched {len(posts)} posts")

    summary = summarize_posts(posts)
    print("Summary created")

    ideas = generate_ideas(summary)
    print("Ideas generated")

    outdir = f"outputs/{datetime.utcnow().strftime('%Y-%m-%d')}"
    render_landing_pages(ideas, outdir)
    print(f"Landing pages saved to {outdir}")

if __name__ == "__main__":
    main()
