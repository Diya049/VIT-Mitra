import requests
import speech_recognition as sr
import pyttsx3

# --- Configuration ---
RASA_API_URL = "http://localhost:5005/webhooks/rest/webhook"
SENDER_ID = "voice_user"

class VoiceAssistant:
    """A simple voice-enabled connector for a Rasa chatbot."""

    def __init__(self):
        """Initializes the Recognizer, text-to-speech engine, and prints a welcome message."""
        self.recognizer = sr.Recognizer()
        self.microphone = sr.Microphone()
        
        # Initialize the text-to-speech engine
        #self.tts_engine = pyttsx3.init()
        
        print("Initializing Voice Assistant...")
        self.speak("V I T voice assistant initialized. How can I help you today?")
        print("Say 'goodbye' to exit.")

    def speak(self, text: str):
        """
        Converts the given text to speech and prints it.
        
        Args:
            text (str): The text to be spoken.
        """
        tts_engine = pyttsx3.init()
        print(f"Bot -> {text}")
        tts_engine.say(text)
        tts_engine.runAndWait()

    def listen(self) -> str:
        """
        Listens for audio from the microphone and converts it to text.

        Returns:
            str: The recognized text from the user's speech. Returns an empty string on error.
        """
        with self.microphone as source:
            print("\nListening...")
            # Adjust for ambient noise to improve accuracy
            self.recognizer.adjust_for_ambient_noise(source)
            try:
                # Listen for the first phrase and extract it into audio data
                audio = self.recognizer.listen(source, timeout=5, phrase_time_limit=10)
            except sr.WaitTimeoutError:
                print("No speech detected. Are you there?")
                return ""
        
        try:
            print("Recognizing...")
            # Recognize speech using Google Web Speech API
            recognized_text = self.recognizer.recognize_google(audio)
            print(f"You -> {recognized_text}")
            return recognized_text
        except sr.UnknownValueError:
            print("Sorry, I did not understand that.")
            return ""
        except sr.RequestError as e:
            print(f"Could not request results from Google Speech Recognition service; {e}")
            return ""

    def send_to_rasa(self, message: str) -> list:
        """
        Sends the user's message to the Rasa server and gets the response.

        Args:
            message (str): The text message from the user.

        Returns:
            list: A list of response dictionaries from Rasa. Returns an empty list on error.
        """
        if not message:
            return []
            
        payload = {
            "sender": SENDER_ID,
            "message": message
        }
        
        try:
            response = requests.post(RASA_API_URL, json=payload)
            response.raise_for_status()  # Raise an exception for bad status codes (4xx or 5xx)
            return response.json()
        except requests.exceptions.RequestException as e:
            print(f"Error communicating with Rasa server: {e}")
            return [{"text": "Sorry, I'm having trouble connecting to the server."}]

    def start(self):
        """Starts the main conversation loop."""
        while True:
            user_input = self.listen()
            
            # Check for an exit command
            if user_input.lower() == "goodbye":
                self.speak("Goodbye!")
                break
            
            # If there is input, send it to Rasa and speak the response
            if user_input:
                rasa_responses = self.send_to_rasa(user_input)
                for bot_message in rasa_responses:
                    self.speak(bot_message.get("text", "I didn't get a proper response."))

if __name__ == "__main__":
    assistant = VoiceAssistant()
    assistant.start()
