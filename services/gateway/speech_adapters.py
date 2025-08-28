# STT/TTS adapters for AWS
import boto3, os, uuid

def transcribe_s3_job_uri(s3_uri: str) -> str:
    client = boto3.client("transcribe", region_name=os.getenv("AWS_REGION","us-east-1"))
    job_name = f"aiint-{uuid.uuid4()}"
    client.start_transcription_job(
        TranscriptionJobName=job_name,
        Media={"MediaFileUri": s3_uri},
        MediaFormat="mp3",
        LanguageCode="en-US"
    )
    return job_name

def synthesize_speech(text: str, voice="Joanna") -> bytes:
    polly = boto3.client("polly", region_name=os.getenv("AWS_REGION","us-east-1"))
    resp = polly.synthesize_speech(Text=text, VoiceId=voice, OutputFormat="mp3")
    return resp["AudioStream"].read()
