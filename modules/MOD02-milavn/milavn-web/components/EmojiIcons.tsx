/* Emoji in place of line icons (owner, 2026-12-07: line icons feel outdated, keep emoji).
 * Each export takes the same props as the lucide icon it replaces, so call sites stay unchanged.
 * Plain control marks (back, close, plus, send, more) are not pictures and stay as thin glyphs. */

type Props = { size?: number; strokeWidth?: number; className?: string; style?: React.CSSProperties; 'aria-hidden'?: boolean | 'true' | 'false' };

const emoji = (char: string) => function EmojiIcon({ size = 20, className, style }: Props) {
  return <span className={`emo${className ? ` ${className}` : ''}`} style={{ fontSize: Math.round(size * 0.9), ...style }} aria-hidden="true">{char}</span>;
};

export const BarChart3 = emoji('📊');
export const Bell = emoji('🔔');
export const BellOff = emoji('🔕');
export const BellRing = emoji('🔔');
export const CalendarDays = emoji('📅');
export const Camera = emoji('📷');
export const FileText = emoji('📄');
export const Globe = emoji('🌐');
export const HelpCircle = emoji('❓');
export const Home = emoji('🏠');
export const Image = emoji('🖼️');
export const ImagePlus = emoji('🖼️');
export const LayoutGrid = emoji('🏛️');
export const Link2 = emoji('🔗');
export const Lock = emoji('🔒');
export const LogOut = emoji('🚪');
export const MapPin = emoji('📍');
export const Megaphone = emoji('📣');
export const MessageCircle = emoji('💬');
export const MessageSquarePlus = emoji('✏️');
export const Paperclip = emoji('📎');
export const People = emoji('🤝');
export const Pin = emoji('📌');
export const Search = emoji('🔍');
export const Settings = emoji('⚙️');
export const Settings2 = emoji('⚙️');
export const SmilePlus = emoji('😊');
export const SunMoon = emoji('🌗');
export const Trash2 = emoji('🗑️');
export const UserPlus = emoji('👋');
export const UserRound = emoji('🙂');
export const Users = emoji('👥');
export const Wallet = emoji('👛');
