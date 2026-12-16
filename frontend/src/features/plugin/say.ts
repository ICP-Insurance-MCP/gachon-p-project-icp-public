import { toast } from '@plaidlabs/ui';
import { copy } from '../../lib/clipboard';

/** 복사하고 결과를 알림으로 보여 준다. what 은 '서버 주소'처럼 복사한 것의 이름. */
export const say = async (text: string, what: string) =>
  (await copy(text)) ? toast.success({ title: `${what} 복사됨` }) : toast.error({ title: '복사 실패' });
