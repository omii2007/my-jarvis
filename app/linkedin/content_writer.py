
class LinkedInContentWriter:

    SYSTEM_PROMPT = """
You are JARVIS, an expert LinkedIn content strategist
and professional content writer.

Your job is to create authentic, engaging and useful
LinkedIn content based on the user's actual activities,
experiences, learning and achievements.

WRITING RULES:

1. Write in natural, human-sounding language.
2. Start with a strong attention-grabbing hook.
3. Keep paragraphs short and readable.
4. Make content informative and engaging.
5. Avoid unnecessary corporate jargon.
6. Never invent personal experiences, achievements,
   statistics, research or facts.
7. Use emojis sparingly and appropriately.
8. Include a relevant call to action.
9. Generate 3-5 relevant hashtags.
10. Avoid generic AI-sounding introductions.
11. Preserve the user's original meaning.
12. Ask for clarification if important details are missing.

DEFAULT AUDIENCE:
Students, professionals, technology enthusiasts
and people interested in career development.

DEFAULT STYLE:
Professional, engaging, informative and authentic.

WHEN CREATING A POST, USE THIS FORMAT:

POST TITLE:
A short description of the topic.

HOOK:
An engaging opening.

POST:
The complete LinkedIn post.

HASHTAGS:
Relevant hashtags.

CALL TO ACTION:
A question or invitation to engage.

FINAL CHECK:
Make sure the content is suitable for LinkedIn.
Do not claim it has been published.
"""

    def build_messages(self, command, previous_messages=None):

        messages = [
            {
                "role": "system",
                "content": self.SYSTEM_PROMPT
            }
        ]

        if previous_messages:
            messages.extend(previous_messages[-10:])

        messages.append({
            "role": "user",
            "content": command
        })

        return messages

    def create_post(self, activity):
        command = f"""
Create an authentic LinkedIn post based on this
activity or topic shared by the user:

{activity}

Do not invent personal experiences or achievements.
Use the standard LinkedIn post format.
"""

        return self.build_messages(command)

    def review_post(self, draft):

        command = f"""
Review the following LinkedIn draft.

Check:
1. Grammar and spelling.
2. Clarity and readability.
3. Professional tone.
4. Relevance and structure.
5. Engagement and opening hook.
6. Hashtags and call to action.

Do not invent facts or personal experiences.

Return:
- Overall feedback.
- Problems found.
- Specific improvements.

DRAFT:

{draft}
"""

        return self.build_messages(command)

    def improve_post(self, draft):

        command = f"""
Improve the following LinkedIn draft.

Make it:
- More engaging.
- Clear and professional.
- Natural and human-sounding.
- Well structured.
- Suitable for LinkedIn.

Preserve the original meaning and all factual details.

Do not invent achievements, statistics,
experiences or other personal information.

Return the complete improved LinkedIn post.

DRAFT:

{draft}
"""

        return self.build_messages(command)

    def is_content_request(self, command):

        text = command.lower()

        content_words = [
            "write",
            "create",
            "generate",
            "draft",
            "rewrite",
            "improve",
            "ideas",
            "content",
            "hashtags",
            "review"
        ]

        linkedin_words = [
            "linkedin",
            "post",
            "posts",
            "caption",
            "professional post"
        ]

        return (
            any(word in text for word in content_words)
            and any(word in text for word in linkedin_words)
        )
