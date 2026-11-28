/**
 * Phase 5 -- Creator Mode Panel
 * Modern, sleek, high-retention creator studio controls
 */
import { useState } from 'react';

export type CreatorModeValues = {
  topic: string;
  voice: string;
  visualStyle: string;
  bgmTone: string;
  channel: string;
};

export type AdvancedValues = {
  policy: string;
  profile: string;
  llmProvider: string;
};

export const TOPIC_INSPIRATIONS = [
  '🔥 GTA 6 Lucia & Jason Trust Mechanics',
  '🌌 The 330M-LY Boötes Cosmic Void',
  '🧬 Turritopsis Biological Immortality',
  '🔐 Why Quantum Computers Break RSA in 2030',
  '🧠 3 Mind-Bending Space Paradoxes',
] as const;

const VOICE_OPTIONS = ['elevenlabs-neural', 'kokoro-local (Neural 160 WPM)', 'edge-tts (default)', 'windows-sapi', 'mock'] as const;
const VISUAL_STYLE_OPTIONS = ['cinematic (Real HD Video)', 'auto', 'documentary', 'minimal', 'vibrant'] as const;
const BGM_TONE_OPTIONS = ['cinematic-dark', 'tech-cyber', 'upbeat-viral', 'mystery-suspense', 'documentary-warm', 'none'] as const;
const POLICY_OPTIONS = ['quality_first', 'cheap_first', 'local_only', 'ollama', 'mock'] as const;
const PROFILE_OPTIONS = ['short_vertical', 'viral_short_vertical', 'long_form', 'podcast'] as const;
const LLM_OPTIONS = ['gemini-flash', 'openrouter', 'ollama-local', 'mock'] as const;

export default function CreatorModePanel({
  onSubmit,
  isPending,
}: {
  onSubmit: (creator: CreatorModeValues, advanced: AdvancedValues) => void;
  isPending: boolean;
}) {
  const [mode, setMode] = useState<'creator' | 'advanced'>('creator');
  const [topic, setTopic] = useState('');
  const [voice, setVoice] = useState<string>(VOICE_OPTIONS[0]);
  const [visualStyle, setVisualStyle] = useState<string>(VISUAL_STYLE_OPTIONS[0]);
  const [bgmTone, setBgmTone] = useState<string>(BGM_TONE_OPTIONS[0]);
  const [channel, setChannel] = useState('default');
  const [policy, setPolicy] = useState<string>(POLICY_OPTIONS[0]);
  const [profile, setProfile] = useState<string>(PROFILE_OPTIONS[0]);
  const [llmProvider, setLlmProvider] = useState<string>(LLM_OPTIONS[0]);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!topic.trim()) return;
    onSubmit(
      { topic: topic.trim(), voice, visualStyle, bgmTone, channel },
      { policy, profile, llmProvider }
    );
  };

  return (
    <form className='creator-mode-panel studio-card' onSubmit={handleSubmit} aria-label='Creator mode production form'>
      <div className='creator-mode-header'>
        <div className='studio-header-title'>
          <span className='studio-glow-pill'>✨ VIRAL STUDIO ENGINE</span>
          <h3 className='studio-title'>Create High-Retention Short</h3>
          <p className='studio-subtitle muted small'>
            1080×1920 Full-Bleed • Real Moving Footage • Kokoro Neural Voice • Kinetic ASS Captions
          </p>
        </div>
        <div className='mode-toggle' role='group' aria-label='Production mode selector'>
          <button
            type='button'
            id='btn-creator-mode'
            className={'mode-toggle-btn' + (mode === 'creator' ? ' active' : '')}
            onClick={() => setMode('creator')}
          >
            ⚡ Quick Studio
          </button>
          <button
            type='button'
            id='btn-advanced-mode'
            className={'mode-toggle-btn' + (mode === 'advanced' ? ' active' : '')}
            onClick={() => setMode('advanced')}
          >
            ⚙️ Advanced
          </button>
        </div>
      </div>

      {/* Quick inspiration chips */}
      <div className='topic-suggestions-container'>
        <span className='suggestions-label muted small'>💡 Trending Ideas:</span>
        <div className='topic-chips'>
          {TOPIC_INSPIRATIONS.map((idea) => (
            <button
              key={idea}
              type='button'
              className='topic-chip-btn'
              onClick={() => setTopic(idea.replace(/^[^\w]+/, ''))}
            >
              {idea}
            </button>
          ))}
        </div>
      </div>

      {/* Creator fields always visible */}
      <div className='creator-fields'>
        <label className='creator-field-full'>
          <span className='creator-field-label'>Topic & Narrative Hook</span>
          <div className='input-wrapper'>
            <input
              id='creator-topic-input'
              className='text-input studio-input'
              type='text'
              value={topic}
              onChange={(e) => setTopic(e.target.value)}
              placeholder='e.g. Why the Boötes Void is the Most Terrifying Place in Space'
              aria-label='Video topic'
              required
            />
            {topic && (
              <button
                type='button'
                className='input-clear-btn'
                onClick={() => setTopic('')}
                title='Clear'
              >
                ✕
              </button>
            )}
          </div>
        </label>

        <label>
          <span className='creator-field-label'>Voice Talent & Pacing</span>
          <select
            id='creator-voice-select'
            className='select-input studio-select'
            value={voice}
            onChange={(e) => setVoice(e.target.value)}
            aria-label='TTS voice'
          >
            {VOICE_OPTIONS.map((v) => (
              <option key={v} value={v}>
                {v}
              </option>
            ))}
          </select>
        </label>

        <label>
          <span className='creator-field-label'>Visual Motion Style</span>
          <select
            id='creator-visual-select'
            className='select-input studio-select'
            value={visualStyle}
            onChange={(e) => setVisualStyle(e.target.value)}
            aria-label='Visual style'
          >
            {VISUAL_STYLE_OPTIONS.map((v) => (
              <option key={v} value={v}>
                {v}
              </option>
            ))}
          </select>
        </label>

        <label>
          <span className='creator-field-label'>Cinematic BGM Tone</span>
          <select
            id='creator-bgm-select'
            className='select-input studio-select'
            value={bgmTone}
            onChange={(e) => setBgmTone(e.target.value)}
            aria-label='Background music tone'
          >
            {BGM_TONE_OPTIONS.map((v) => (
              <option key={v} value={v}>
                {v}
              </option>
            ))}
          </select>
        </label>

        <label>
          <span className='creator-field-label'>Channel Profile</span>
          <input
            id='creator-channel-input'
            className='text-input studio-input'
            type='text'
            value={channel}
            onChange={(e) => setChannel(e.target.value)}
            aria-label='Channel'
          />
        </label>
      </div>

      {/* Advanced fields only in advanced mode */}
      {mode === 'advanced' && (
        <div className='advanced-fields'>
          <div className='advanced-fields-label muted small'>Advanced Engine Overrides</div>
          <label>
            <span className='creator-field-label'>Policy</span>
            <select
              id='advanced-policy-select'
              className='select-input studio-select'
              value={policy}
              onChange={(e) => setPolicy(e.target.value)}
              aria-label='Production policy'
            >
              {POLICY_OPTIONS.map((v) => (
                <option key={v} value={v}>
                  {v}
                </option>
              ))}
            </select>
          </label>
          <label>
            <span className='creator-field-label'>Render Format Profile</span>
            <select
              id='advanced-profile-select'
              className='select-input studio-select'
              value={profile}
              onChange={(e) => setProfile(e.target.value)}
              aria-label='Production profile'
            >
              {PROFILE_OPTIONS.map((v) => (
                <option key={v} value={v}>
                  {v}
                </option>
              ))}
            </select>
          </label>
          <label>
            <span className='creator-field-label'>LLM Scripting Engine</span>
            <select
              id='advanced-llm-select'
              className='select-input studio-select'
              value={llmProvider}
              onChange={(e) => setLlmProvider(e.target.value)}
              aria-label='LLM provider'
            >
              {LLM_OPTIONS.map((v) => (
                <option key={v} value={v}>
                  {v}
                </option>
              ))}
            </select>
          </label>
        </div>
      )}

      <div className='start-form-actions'>
        <div className='production-quality-pills'>
          <span className='quality-pill'>🎯 1080×1920 (9:16)</span>
          <span className='quality-pill'>⚡ 160 WPM Neural</span>
          <span className='quality-pill'>🔥 Kinetic Neon Pop</span>
          <span className='quality-pill'>🎵 -15dB Ducking</span>
        </div>
        <button
          id='btn-start-production'
          className='primary-btn start-production-btn'
          type='submit'
          disabled={!topic.trim() || isPending}
        >
          {isPending ? '⚡ Producing Video…' : '▶ Start Production'}
        </button>
      </div>
    </form>
  );
}
